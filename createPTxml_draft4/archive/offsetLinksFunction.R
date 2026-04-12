
# offset links so that bus stops associate with link on correct side of road (heading in
# right direction)

library(lwgeom)
library(geosphere)

offsetLinks <- function(links){
 
  l <- links
  
  #add start and end points using lwgeom::st_startpoint / st_endpoint
  l <- l %>% mutate(start = st_startpoint(st_geometry(l))) %>% mutate(end = st_endpoint(st_geometry(l)))
  l$start <- l$start %>% st_transform(4326) # transform to WGS84 so that bearing() function works
  l$end <- l$end %>% st_transform(4326) # transform to WGS84 so that bearing() function works 
  
  #use geosphere::bearing to calculate bearing from these two points
  l$bearing <- integer (nrow(l))
  lrev <- l %>% filter( direction == "oneway" | direction == "twoway" ) %>% 
    mutate(bearing = bearing(st_coordinates(end),st_coordinates(start)))   # direction attribute
  lfor <- l %>% filter( direction == "reverse" ) %>%  # gets lines in both directions
    mutate(bearing = bearing(st_coordinates(start),st_coordinates(end)))
  l <- rbind(lrev,lfor)
  rm(lrev,lfor)
  
  #use FILTER to mutate bearing into 8 compass points
  lN <- l %>% filter(bearing >= -22.5 & bearing < 22.5) %>% mutate(compass = "N")
  lNE <- l %>% filter(bearing >= 22.5 & bearing < 67.5) %>% mutate(compass = "NE")
  lE <- l %>% filter(bearing >= 67.5 & bearing < 112.5) %>% mutate(compass = "E")
  lSE <- l %>% filter(bearing >= 112.5 & bearing < 157.5) %>% mutate(compass = "SE")
  lS <- l %>% filter(bearing >= 157.5 & bearing <= 180 | bearing >= -180 & bearing <= -157.5 ) %>% mutate(compass = "S")
  lSW <- l %>% filter(bearing >= -157.5 & bearing < -112.5) %>% mutate(compass = "SW")
  lW <- l %>% filter(bearing >= -112.5 & bearing < -67.5) %>% mutate(compass = "W")
  lNW <- l %>% filter(bearing >= -67.5 & bearing < -22.5) %>% mutate(compass = "NW")
  
  
  #depending on bearing, move sf object accordingly - affine transformation.
  lN <- lN %>% mutate(geometry = st_geometry(lN)+ c(-1,0))
  lNE <- lNE %>% mutate(geometry = st_geometry(lNE)+ c(-1,1))
  lE <- lE %>% mutate(geometry = st_geometry(lE)+ c(0,1))
  lSE <- lSE %>% mutate(geometry = st_geometry(lSE)+ c(1,1))
  lS <- lS %>% mutate(geometry = st_geometry(lS)+ c(1,0))
  lSW <- lSW %>% mutate(geometry = st_geometry(lSW)+ c(1,-1))
  lW <- lW %>% mutate(geometry = st_geometry(lW)+ c(0,-1))
  lNW <- lNW %>% mutate(geometry = st_geometry(lNW)+ c(-1,-1))
  
  l <- rbind(lN,lNE,lE,lSE,lS,lSW,lW,lNW)
  rm(lN,lNE,lE,lSE,lS,lSW,lW,lNW)
  
  l <- l %>% st_set_crs(27700)
  
}



