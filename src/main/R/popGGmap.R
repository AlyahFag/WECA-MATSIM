################
library(tidyverse)
# plot population for WofE
setwd("~/matsim/analysis")
source("rScript/makePopObjects.R")

library(sf)
library(basemaps)

mapboxToken <- "pk.eyJ1IjoidG9tYWx4MTQiLCJhIjoiY2pvd2ppNXhkMXNldDNra2Y4ZzJqc3N6OCJ9.nwJwnm2roDCjlA86xn6DCQ"

# basemap

myPop <- st_set_crs(myPop,27700)
myPopLatLon1 <- st_transform(myPop,3857)

myPopXY <- do.call(rbind, st_geometry(myPop)) %>% as.tibble() %>% setNames(c("x","y"))
myPopXY <- cbind(myPop,myPopXY)

myPopLatLon2 <- do.call(rbind, st_geometry(myPopLatLon1)) %>% as.tibble() %>% setNames(c("x","y"))
myPopLatLon <- cbind(myPopLatLon1,myPopLatLon2)

myExt2 <- st_bbox(myPopLatLon)



baseMap <- basemap_ggplot(ext= myExt2, map_service = "carto", map_type = "light" )
baseMap <- basemap_gglayer(ext= myExt2, map_service = "carto", map_type = "light" )

# hexbin chart

#ggplot() + popMap + geom_hex(data = myPopLatLon %>% select(x,y), aes(x=x,y=y), bins = 50) +
  #scale_fill_continuous(type = "viridis")+
 # theme_bw()

popMap <- ggplot(myPopLatLon %>% filter(activity %in% c("work","home","shop","leisure")))+
  
  geom_density2d_filled(aes(x=x,y=y))+
  facet_wrap(~activity)

popMap <- #ggplot()+
  baseMap +
  geom_density2d(data = myPopLatLon %>% filter(activity %in% c("work","home","shop","leisure")),
                 aes(x=x,y=y,color = ..level..))+
  scale_color_viridis_c()+
  facet_wrap(~activity)

ggsave(popMap, filename= "popHexBinMap.jpg", width = 11, height = 8)


