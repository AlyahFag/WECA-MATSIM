###### Analysis of pop attributes ##########

### input :  
###          - population plans data frame
###          - output area shapefile
### output :
###          - chloropleth maps of attribute data
###

# 1 setup imports etc
library(leaflet)
setwd("~/matsim/analysis")
plans <- readRDS("~/matsim/dataPrep/population/rScript/xmlTree/WofEpop_5pc.rds")
OAs <- st_read("~/matsim/dataPrep/population/shp/WofE_OA.shp")

OAs <- st_transform(OAs, 4326)


# 2 count attributes per OA

OAattrCount <- plans %>% select(OA, starts_with("attr.")) %>% group_by(OA) %>% 
  summarise(BME = sum(attr.BME), noCar = sum(attr.carAvailable == FALSE))

OAattrCount <- left_join(OAs, OAattrCount, by = c("OA11CD" = "OA")) %>% rename(OA = OA11CD)

# 3 chloropleth map

palBME <- colorBin( palette="Blues", 5,domain=OAattrCount$BME, na.color="transparent")
palNoCar <- colorBin( palette="Reds", 5,domain=OAattrCount$noCar, na.color="transparent")

p <- leaflet(OAattrCount,
             options = leafletOptions(minZoom = 10, maxZoom = 20)) %>% 
  addPolygons(fillColor = ~palBME(BME), fillOpacity = 0.6, color = "#444444", weight = .1, group = "Black and Minority Ethnicity") %>% 
  addPolygons(fillColor = ~palNoCar(noCar), fillOpacity = 0.6, color = "#444444", weight = .1, group = "No Car Availability") %>% 
  addProviderTiles(providers$CartoDB.Positron) %>% 
  addLayersControl(
    baseGroups = c("Black and Minority Ethnicity", "No Car Availability"),
    options = layersControlOptions(collapsed = FALSE, title = "Agent Attributes")
    
  )

#p <- partial_bundle(p)
htmlwidgets::saveWidget(p, "~/intelliJ/analysisInR/xml/pop/leaflet_attr.html")
p

gg <- ggplot() +
  geom_sf(data = OAattrCount, mapping = aes(fill = noCar), alpha = 0.6, color=NA) +
  scale_fill_viridis_c(option = "plasma", direction = -1)
gg











