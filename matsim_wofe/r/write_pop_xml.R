###################################
## WRITE MATSIM POPULATION XML   ##
###################################
##
## Converts pop_5000.rds (R data frame output from pop_plans.R)
## into a MATSim plans_v4 XML file that can be read by MATSim as
## the inputPlansFile.
##
## Input:  pop_data_frame/pop_5000.rds
## Output: pop_data_frame/pop_5000.xml
##
## Usage:
##   setwd("C:/Users/ek23960/Documents/GitHub/WECA-MATSIM/matsim_wofe")
##   source("r/write_pop_xml.R")
##
## Author: Alyah
###################################

library(hms)

# ── CONFIG ──────────────────────────────────────────────────
INPUT_RDS  <- "pop_data_frame/pop_5000_bus6and7.rds"
OUTPUT_XML <- "pop_data_frame/pop_5000_bus6and7.xml"

# Default leg mode between activities.
# "car" is a safe initial mode because the road network is complete;
# MATSim's replanning will naturally shift some agents to pt/bike/walk
# based on activity locations and mode utility scoring.
# This is the methodologically cleaner approach: let agents behave
# realistically, then count PT boardings for comparison with tickets
# (tickets as VALIDATION, not creation).
LEG_MODE <- "car"

# ── LOAD ────────────────────────────────────────────────────
cat("Loading", INPUT_RDS, "...\n")
pop <- readRDS(INPUT_RDS)
cat("  ", nrow(pop), "agents,", ncol(pop), "columns\n")

# ── HELPERS ─────────────────────────────────────────────────

# Format a time value (seconds, integer, hms, or string) as HH:MM:SS
fmt_time <- function(t) {
  if (is.null(t) || is.na(t)) return(NA_character_)
  if (inherits(t, "hms")) {
    s <- as.integer(as.numeric(t))
  } else if (is.numeric(t)) {
    s <- as.integer(t)
  } else {
    # Strings like "18:50:00.245287" -> "18:50:00"
    str <- as.character(t)
    if (grepl("^\\d{1,2}:\\d{2}:\\d{2}", str)) {
      return(substr(str, 1, 8))
    }
    return(NA_character_)
  }
  if (is.na(s) || s < 0) return(NA_character_)
  hh <- s %/% 3600
  mm <- (s %% 3600) %/% 60
  ss <- s %% 60
  sprintf("%02d:%02d:%02d", hh, mm, ss)
}

# Escape a string for XML attribute values
xml_esc <- function(s) {
  s <- gsub("&",  "&amp;",  s, fixed = TRUE)
  s <- gsub("<",  "&lt;",   s, fixed = TRUE)
  s <- gsub(">",  "&gt;",   s, fixed = TRUE)
  s <- gsub("\"", "&quot;", s, fixed = TRUE)
  s
}

car_avail_value <- function(x) {
  if (isTRUE(x)) "always" else "never"
}

# Build the activity chain for ONE agent row
build_plan <- function(row) {
  acts <- c()

  # Act 1 is always "home" with home.X/home.Y
  home_x <- row[["home.X"]]
  home_y <- row[["home.Y"]]
  act1_end <- fmt_time(row[["Act.1.End"]])

  # Subsequent acts: look at Act.2 ... Act.7 (type) and Act.N.X / Act.N.Y
  n_max <- 7
  act_lines <- character(0)

  # First activity (home)
  if (!is.na(act1_end)) {
    act_lines <- c(act_lines,
      sprintf('             <act type="home" x="%s" y="%s" end_time="%s" />',
              home_x, home_y, act1_end))
  } else {
    act_lines <- c(act_lines,
      sprintf('             <act type="home" x="%s" y="%s" />',
              home_x, home_y))
  }

  # Intermediate acts 2..6 (if they exist and have non-empty type)
  last_filled <- 1
  for (i in 2:n_max) {
    act_col  <- paste0("Act.", i)
    x_col    <- paste0("Act.", i, ".X")
    y_col    <- paste0("Act.", i, ".Y")
    end_col  <- paste0("Act.", i, ".End")

    act_type <- if (act_col %in% names(row)) as.character(row[[act_col]]) else ""
    if (is.na(act_type) || act_type == "" || act_type == "0") next
    if (!(x_col %in% names(row))) next

    ax <- row[[x_col]]
    ay <- row[[y_col]]
    if (is.na(ax) || ax == 0) next  # skip if no coords

    aend <- if (end_col %in% names(row)) fmt_time(row[[end_col]]) else NA_character_

    if (!is.na(aend)) {
      act_lines <- c(act_lines,
        sprintf('             <leg mode="%s" />', LEG_MODE),
        sprintf('             <act type="%s" x="%s" y="%s" end_time="%s" />',
                xml_esc(act_type), ax, ay, aend))
    } else {
      act_lines <- c(act_lines,
        sprintf('             <leg mode="%s" />', LEG_MODE),
        sprintf('             <act type="%s" x="%s" y="%s" />',
                xml_esc(act_type), ax, ay))
    }
    last_filled <- i
  }

  # Final leg + return home (no end_time)
  # Only add if last act wasn't already home
  last_type <- if (last_filled >= 2) {
    as.character(row[[paste0("Act.", last_filled)]])
  } else {
    "home"
  }
  if (!identical(tolower(last_type), "home")) {
    act_lines <- c(act_lines,
      sprintf('             <leg mode="%s" />', LEG_MODE),
      sprintf('             <act type="home" x="%s" y="%s" />',
              home_x, home_y))
  }

  act_lines
}

# ── WRITE ───────────────────────────────────────────────────
cat("Writing", OUTPUT_XML, "...\n")

con <- file(OUTPUT_XML, open = "w", encoding = "UTF-8")
writeLines('<?xml version="1.0" encoding="utf-8"?>', con)
writeLines('<!DOCTYPE plans SYSTEM "http://www.matsim.org/files/dtd/plans_v4.dtd">', con)
writeLines('', con)
writeLines('<plans>', con)
writeLines('', con)

n_written <- 0
for (i in seq_len(nrow(pop))) {
  row <- pop[i, ]
  agent_id  <- xml_esc(as.character(row[["agentName"]]))
  car_avail <- car_avail_value(row[["attr.carAvailable"]])
  license   <- if (isTRUE(row[["attr.carAvailable"]])) "yes" else "no"

  writeLines(sprintf('    <person id="%s" car_avail="%s" license="%s">',
                     agent_id, car_avail, license), con)
  writeLines('', con)
  writeLines('        <plan>', con)
  for (line in build_plan(row)) writeLines(line, con)
  writeLines('        </plan>', con)
  writeLines('    </person>', con)
  writeLines('', con)

  n_written <- n_written + 1
  if (n_written %% 500 == 0) cat("   ", n_written, "agents written...\n")
}

writeLines('</plans>', con)
close(con)

cat("\nDone. Wrote", n_written, "agents to:\n  ",
    normalizePath(OUTPUT_XML, mustWork = FALSE), "\n")
cat("\nNext steps:\n")
cat("  1. Copy/move the XML to scenarios/weca/ (or point the config at it directly)\n")
cat('  2. Edit scenarios/weca/bus6or7_config.xml line:\n')
cat('        <param name="inputPlansFile" value="bus6or7_5k.xml" />\n')
cat('     Change to:\n')
cat('        <param name="inputPlansFile" value="pop_5000.xml" />\n')
cat("  3. Re-run MATSim (via MATSimGUI in Eclipse)\n")
