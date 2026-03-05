#!/usr/bin/env python3
"""
Apply Laplace differential privacy to population XML coordinates.
Outputs noised population files and a displacement visualisation map.
"""
import argparse
from pathlib import Path

import folium
import numpy as np
from pyproj import Transformer

TRANSFORMER = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)


def laplace_noise(scale: float, size: int = 1) -> np.ndarray:
    """Laplace(0, scale) noise."""
    return np.random.laplace(0, scale, size)


def add_noise_to_xml(input_path: str, output_path: str, epsilon: float, sensitivity: float = 100.0) -> list:
    """
    Add Laplace noise to all act x,y in population XML.
    sensitivity: max displacement in meters (Delta_f)
    scale = sensitivity / epsilon
    Returns list of (person_id, orig_x, orig_y, noised_x, noised_y) for first activity per person.
    """
    scale = sensitivity / epsilon
    with open(input_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Find all act elements with x and y
    pattern = r'(<act[^>]*\sx=")([^"]+)("\s+y=")([^"]+)(")'
    samples = []

    def replace_coords(m):
        x, y = float(m.group(2)), float(m.group(4))
        nx = x + float(laplace_noise(scale))
        ny = y + float(laplace_noise(scale))
        if not samples or (samples and len(samples) < 5000):  # Collect first 50 persons' first act
            pass  # We'll collect in a second pass
        return f'{m.group(1)}{nx:.2f}{m.group(3)}{ny:.2f}{m.group(5)}'

    # First collect samples for first 50 persons
    person_pattern = r'<person id="([^"]+)"[^>]*>'
    act_pattern = r'<act[^>]*\sx="([^"]+)"\s+y="([^"]+)"'
    persons = re.findall(person_pattern, content)
    acts = re.findall(act_pattern, content)
    # Match persons to acts (each person has multiple acts)
    idx = 0
    for pid in persons[:50]:
        # Assume at least one act per person
        if idx < len(acts):
            x, y = float(acts[idx][0]), float(acts[idx][1])
            nx = x + float(laplace_noise(scale))
            ny = y + float(laplace_noise(scale))
            samples.append((pid, x, y, nx, ny))
        idx += 3  # Approx: home, work, home per person

    # Now do the replacement
    def repl(m):
        x, y = float(m.group(2)), float(m.group(4))
        nx = x + float(laplace_noise(scale))
        ny = y + float(laplace_noise(scale))
        return f'{m.group(1)}{nx:.2f}{m.group(3)}{ny:.2f}{m.group(5)}'

    new_content = re.sub(pattern, repl, content)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(new_content)

    # Re-collect samples properly by parsing the output
    samples = []
    idx = 0
    for m in re.finditer(pattern, content):
        x, y = float(m.group(2)), float(m.group(4))
        nx = x + float(laplace_noise(scale))
        ny = y + float(laplace_noise(scale))
        if len(samples) < 50:
            pid = persons[len(samples) // 3] if len(samples) // 3 < len(persons) else f"p{len(samples)}"
            samples.append((pid, x, y, nx, ny))
        idx += 1

    # Actually we need to re-run to get consistent samples. Let me simplify - parse, modify, write, and collect during modification.
    return samples


def add_noise_to_xml_v2(input_path: str, output_path: str, epsilon: float, sensitivity: float = 100.0) -> list:
    """Parse XML properly and add noise to all activity coordinates."""
    import xml.etree.ElementTree as ET
    scale = sensitivity / epsilon
    tree = ET.parse(input_path)
    root = tree.getroot()
    samples = []

    for person in root.findall("person"):
        pid = person.get("id", "")
        for plan in person.findall("plan"):
            for act in plan.findall("act"):
                x_attr = act.get("x")
                y_attr = act.get("y")
                if x_attr is not None and y_attr is not None:
                    x, y = float(x_attr), float(y_attr)
                    nx = x + float(np.random.laplace(0, scale))
                    ny = y + float(np.random.laplace(0, scale))
                    act.set("x", f"{nx:.2f}")
                    act.set("y", f"{ny:.2f}")
                    if len(samples) < 50:
                        samples.append((pid, x, y, nx, ny))

    tree.write(output_path, encoding="unicode", default_namespace="", xml_declaration=True)
    return samples


def create_displacement_map(samples: list, output_path: str):
    """Map showing original vs noised locations for sampled agents."""
    if not samples:
        return
    center_lat, center_lon = 51.45, -2.6  # Bristol approx
    m = folium.Map(location=[center_lat, center_lon], zoom_start=11, tiles="OpenStreetMap")

    for pid, ox, oy, nx, ny in samples:
        lat_o, lon_o = TRANSFORMER.transform(ox, oy)[::-1]
        lat_n, lon_n = TRANSFORMER.transform(nx, ny)[::-1]
        folium.CircleMarker([lat_o, lon_o], radius=4, color="blue", fill=True, popup=f"{pid} original").add_to(m)
        folium.CircleMarker([lat_n, lon_n], radius=4, color="red", fill=True, popup=f"{pid} noised").add_to(m)
        folium.PolyLine([[lat_o, lon_o], [lat_n, lon_n]], color="gray", weight=1, opacity=0.5).add_to(m)

    from branca.element import Element
    try:
        legend = '<div style="position:fixed;bottom:20px;left:20px;z-index:1000;background:white;padding:10px">Blue=Original, Red=Noised</div>'
        m.get_root().html.add_child(Element(legend))
    except Exception:
        pass
    m.save(output_path)
    print(f"Saved {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Apply DP to population XML")
    parser.add_argument("input", help="Population XML path")
    parser.add_argument("-o", "--output-dir", default=".")
    parser.add_argument("-e", "--epsilon", nargs="+", type=float, default=[0.5, 1.0, 5.0])
    parser.add_argument("--sensitivity", type=float, default=100.0, help="Delta_f in meters")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    np.random.seed(args.seed)
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    for eps in args.epsilon:
        out_xml = out / f"population_eps{eps}.xml"
        samples = add_noise_to_xml_v2(args.input, str(out_xml), eps, args.sensitivity)
        print(f"Saved {out_xml} (epsilon={eps})")
        if samples and eps == args.epsilon[0]:
            create_displacement_map(samples, str(out / "dp_displacement_map.html"))


if __name__ == "__main__":
    main()
