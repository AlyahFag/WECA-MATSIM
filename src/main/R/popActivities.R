

###################################################

library(tidyverse)

# activity locations


plans <- readRDS("~/matsim/dataPrep/population/rScript/xmlTree/WofEpop_5pc.rds")

acts <- plans %>% select(-ends_with("End"))  # remove the end time variables
acts <- acts %>% dplyr::rename(Act.1.X = home.X, Act.1.Y = home.Y) %>% 
  select(agentName, planType,starts_with("Act."))

acts <- acts %>% pivot_longer(cols = c("Act.1","Act.2","Act.3","Act.4","Act.5","Act.6","Act.7"), 
                     names_to = "ActNum", values_to = "ActVal") %>% 
        mutate(ActNum = as.integer(str_remove(ActNum, "Act.")))

acts <- acts %>% pivot_longer(cols = Act.1.X:Act.2.Y, names_to = c("actLocNum", "coord"),
                              names_pattern = "Act.(.).(.)")

acts <- acts %>% filter(value != 0)
acts <- acts %>% filter(ActNum == actLocNum) %>% select(-actLocNum)
acts <- acts %>% pivot_wider(names_from = coord, values_from = value)

#####

workLocs <- acts %>% filter(ActVal == "work") %>% select(-ActNum) %>% unique()
workLocs <- workLocs %>% mutate(workSector = str_sub(planType, 1, 4))
workLocs$workSector <- str_replace_all(workLocs$workSector, "OFFC", "office")
workLocs$workSector <- str_replace_all(workLocs$workSector, "INDY", "industrial")
workLocs$workSector <- str_replace_all(workLocs$workSector, "EDUC", "education")
workLocs$workSector <- str_replace_all(workLocs$workSector, "HLTH", "health")
workLocs$workSector <- str_replace_all(workLocs$workSector, "HIGH", "retail")
workLocs$workSector <- str_replace_all(workLocs$workSector, "CONS", "construction")

#####

workLocs <- st_as_sf(workLocs, crs = 27700, coords = c("X", "Y")) %>% st_transform(crs=4326)
workLocs <- workLocs %>% cbind(st_coordinates(workLocs))


######

pal <- c('#66c2a5','#fc8d62','#8da0cb','#e78ac3','#a6d854','#ffd92f')
sec <- c("industrial", "office","education", "health", "retail","construction")
workSectorPalette <- leaflet::colorFactor(palette = pal, domain = sec)
rm(pal,sec)


####

p <- leaflet(options = leafletOptions(minZoom = 10, maxZoom = 20, zoomControl = FALSE)) %>%
  addProviderTiles(provider = providers$CartoDB.DarkMatterNoLabels) %>% 
  #addPolygons(data = mybboxpoly, fill = FALSE) %>% 
  addCircles(data = workLocs, lng = ~X, lat = ~Y,
             radius = 10, stroke = FALSE, fillOpacity = 0.3, fillColor = ~workSectorPalette(workSector)) #%>% 
  #addCircleMarkers(data = workLocs, lng = ~X, lat = ~Y,
   #                radius = 10, stroke = FALSE, fillOpacity = 0.0, fillColor = "#222222",
   #                popup = ~paste0("<b>agent ref.:</b> ", agentName, "<br>",
  #                                "<b>plan type: </b>", planType, "<br>",
  #                                 "<b>work sector: </b>", workSector))

p <- p %>%   addLegend(data = workLocs,"topright", 
                           pal = workSectorPalette, 
                           values = ~workSector) 

p
















