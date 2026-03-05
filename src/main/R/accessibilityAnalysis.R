## Accessibility analysis

# setup

library(ggmap)
library(ggthemes)

source("~/matsim/analysis/rScript/getEventsDF.R") # for loading events df 
                                                  # (with travel modes)

source("~/matsim/analysis/rScript/makePopObjects.R") # for loading pop df 
                                                     # (with xy for home locations)

setwd("~/matsim/analysis")
#plans <- readRDS("~/matsim/dataPrep/population/rScript/xmlTree/WofEpop_5pc.rds")
OAs <- st_read("~/matsim/dataPrep/population/shp/WofE_OA.shp")

# make sure the pop and events dfs have the same crs
myPop <- st_set_crs(myPop, 27700)

#OAs <- st_transform(OAs, 4326)

######################################################
##### percentage who use pt (to reach workplace) #####
######################################################

# spatial join to get OA for each agents's home location
myPopHome <- st_intersection(myPop, OAs) %>% filter(activity == "home") %>% 
  select(agentName = agentID, OA = OA11CD)

# df with only agents who use pt incl. OA
ptAgents <- myEventsDF %>% filter(legMode == "pt") %>% select(agentName = person)

# join two dfs to retain ptAgents with OA and point geom
ptAgents <- left_join(ptAgents, myPopHome) 
ptAgents <- ptAgents %>% cbind(st_coordinates(ptAgents$geometry))

# count 'pt using agents' per OA
ptAgentsOA <- ptAgents %>% group_by(OA) %>% dplyr::summarise(ptUsers = n())
ptAgentsOA <- left_join(ptAgentsOA, OAs, by = c("OA" = "OA11CD")) %>% st_as_sf()

# use points in ptAgents to plot hexbin map
###########################################
#####
# get basemap using ggmap and googlemapAPI 
# (might need to register: 
# register_google(key = "AIzaSyAjU0kENBPLO-4hhoTGf_OrxUE3QAxTG1c"))

# convert to EPSG:4326
ptAgents <- ptAgents %>% select(-X,-Y) %>%  st_as_sf(crs=27700) %>%  
  st_transform(crs = 4326) 
ptAgents <- ptAgents %>% cbind(st_coordinates(ptAgents$geometry))  

bbox <- st_bbox(ptAgents)

# create a background map
basemap <- get_stamenmap(bbox= c(left=bbox[[1]],bottom=bbox[[2]],right=bbox[[3]],top=bbox[[4]]),
                         zoom = 13,maptype = "terrain") %>% ggmap()

# density plot over the basemap
basemap + geom_density_2d_filled(aes(x=X, y=Y), data = ptAgents, bins=9,
                                 geom="polygon", alpha=0.5)+
  scale_fill_brewer(palette = 2) + theme_few() + labs(x = "", y= "") +
  theme(legend.position = "none", axis.text = element_blank())

##########################################################
###         isolate pt trips - i.e. get origin         ###
###      and destination for trips taken by pt         ###
##########################################################



onlyPT <- myEventsDF %>% select(time, type, person, actType) 
onlyPT <-onlyPT %>% filter(!is.na(actType)) 
onlyPT <- onlyPT %>% group_by(person) %>%  
              filter(lag(grepl("pt interaction", actType)) |    # to get only actTypes which  
              lead(grepl("pt interaction", actType)) ) %>%      # start or end with a pt trip
              ungroup()                                                                     

# get pairs of actTypes on separate rows

onlyPT <- onlyPT %>% filter(actType != "pt interaction") 

onlyPT <- onlyPT %>% group_by(person) %>%                      # tripNum col is ordered pair 
  mutate(tripNum = rep(1:10,each=2, length.out=n()))           # of trips

onlyPT <- onlyPT %>% pivot_wider(names_from = c(type), values_from = c(actType))

actEnds <- onlyPT %>% select(endTime = time, person, tripNum, actend)  %>% na.omit()
actStart <- onlyPT %>% select(startTime = time, person, tripNum, actstart) %>% na.omit()

onlyPT <- full_join(actEnds,actStart, by = c("person","tripNum")) %>% ungroup()

popActXY <- cbind(myPop, st_coordinates(myPop))
popActXY$geometry <- NULL

onlyPT <- left_join(onlyPT, popActXY, by = c("person" = "agentID", "actstart" = "activity")) %>%
  rename(startX = X, startY = Y)
onlyPT <- left_join(onlyPT, popActXY, by = c("person" = "agentID", "actend" = "activity")) %>% 
  rename(endX = X, endY = Y)

onlyPT$geom = sprintf("LINESTRING(%s %s, %s %s)", 
                      onlyPT$startX, onlyPT$startY, onlyPT$endX, onlyPT$endY)
onlyPT <- st_as_sf(onlyPT, wkt = "geom", crs = 27700)
onlyPT <- st_transform(onlyPT, 4326)

ggplot(onlyPT) + geom_sf()    # 'as the crow flies' origin-destination lines. needs styling

##########################################################
###   isolate car,walk,bike trips - i.e. get origin    ###
###  and destination for trips taken by these modes    ###
##########################################################

# to do - turn this into a function that takes 'mode' as a variable

onlyCar <- myEventsDF %>% select(time, type, person, actType, legMode) 
onlyCar <- onlyCar %>% unite(actType, c(actType, legMode), na.rm = TRUE)
onlyCar <- onlyCar %>% filter(actType != "")
onlyCar <- onlyCar %>% group_by(person) %>%  
  filter(lag(grepl("car", actType)) |    # to get only actTypes which start 
           lead(grepl("car", actType)) ) %>%      # or end with a pt trip
  ungroup()

onlyCar <- onlyCar %>% filter(actType != "car") 

onlyCar <- onlyCar %>% group_by(person) %>%                      # tripNum col is ordered 
  mutate(tripNum = rep(1:10,each=2, length.out=n()))             # pair of trips

onlyCar <- onlyCar %>% pivot_wider(names_from = c(type), values_from = c(actType))

actEnds <- onlyCar %>% select(endTime = time, person, tripNum, actend)  %>% na.omit()
actStart <- onlyCar %>% select(startTime = time, person, tripNum, actstart) %>% na.omit()

onlyCar <- full_join(actEnds,actStart, by = c("person","tripNum")) %>% ungroup()

onlyCar <- left_join(onlyCar, popActXY, by = c("person"="agentID", "actend"="activity")) %>%
  rename(startX = X, startY = Y)
onlyCar <- left_join(onlyCar, popActXY, by = c("person"="agentID", "actstart"="activity")) %>% 
  rename(endX = X, endY = Y)

onlyCar$geom = sprintf("LINESTRING(%s %s, %s %s)", 
                       onlyCar$startX, onlyCar$startY, onlyCar$endX, onlyCar$endY)
onlyCar <- st_as_sf(onlyCar, wkt = "geom", crs = 27700)
onlyCar <- st_transform(onlyCar, 4326)

ggplot(onlyCar) + geom_sf() # 'as the crow flies' origin-destination lines. needs styling


##########################################
## function: get df of OD lines by mode ##
##########################################

allModeDF <- myEventsDF %>% select(time, type, person, actType, legMode) 
allModeDF <- allModeDF %>% unite(actType, c(actType, legMode), na.rm = TRUE)
allModeDF <- allModeDF %>% filter(actType != "")

popActXY <- cbind(myPop, st_coordinates(myPop))
popActXY$geometry <- NULL

ODmodeLines <- function(allModeDF = allModeDF, popActXY = popActXY, mode) {
  df <- allModeDF %>% group_by(person) %>%
    filter(if(mode == "pt" ) !actType %in% c("pt interaction", "walk") 
           else TRUE ) %>% 
    filter(!actType == "pt interaction") %>% 
    filter(lag(grepl(mode, actType)) |         # to get only actTypes which start 
             lead(grepl(mode, actType)) ) %>%  # or end with the mode
    ungroup()
  
  #df <- df %>% filter(if(mode == "pt" ) !actType %in% c(mode, "walk") 
   #                   else !actType %in% c(mode, "pt interaction") ) 
  
  df <- df %>% filter(!actType %in% c(mode, "pt interaction")) 
  
  df <- df %>% group_by(person) %>%                      # tripNum col is ordered 
    dplyr::mutate(tripNum = rep(1:10,each=2, length.out= n()))             # pair of trips
  
  df <- df %>% pivot_wider(names_from = c(type), values_from = c(actType))
  
  actEnds <- df %>% select(endTime = time, person, tripNum, actend)  %>% na.omit()
  actStart <- df %>% select(startTime = time, person, tripNum, actstart) %>% na.omit()
  
  df <- full_join(actEnds,actStart, by = c("person","tripNum")) %>% ungroup()
  
  df <- df %>% filter(!is.na(actstart)) %>% filter(!is.na(actend))  # removes walking trips to
                                                                    # and from pt stops
  
  df <- left_join(df, popActXY, by = c("person"="agentID", "actend"="activity")) %>%
    dplyr::rename(startX = X, startY = Y)
  df <- left_join(df, popActXY, by = c("person"="agentID", "actstart"="activity")) %>% 
    dplyr::rename(endX = X, endY = Y)
  
  df$geom = sprintf("LINESTRING(%s %s, %s %s)", 
                         df$startX, df$startY, df$endX, df$endY)
  df <- st_as_sf(df, wkt = "geom", crs = 27700)
  df <- st_transform(df, 4326)
}

onlyBike <- ODmodeLines(allModeDF = allModeDF, popActXY = popActXY, mode = "bike")
onlyWalk <- ODmodeLines(allModeDF = allModeDF, popActXY = popActXY, mode = "walk")
onlyPT <- ODmodeLines(allModeDF = allModeDF, popActXY = popActXY, mode = "pt")
onlyCar <- ODmodeLines(allModeDF = allModeDF, popActXY = popActXY, mode = "car")

#ggplot(df) + geom_sf()

 ###################
### create map of OD
###################
# create a background map
bbox <- st_bbox(onlyCar)
basemap <- get_stamenmap(bbox= c(left=bbox[[1]],bottom=bbox[[2]],right=bbox[[3]],top=bbox[[4]]),
                         zoom = 11,maptype = "terrain-background", color = "bw") %>% ggmap()

myOrange <- "#ff6d1f"
myPurple <- "#dd1fff"
myBlue <- "#1fb1ff"
myGreen <- "#41ff1f"

### function: create mode trips map

ODtripMap <- function(data, mode = c("car", "pt", "bike", "walk"), colour){
  
  basemap + 
    geom_sf(data = data, aes(), colour = colour, size = 0.2, alpha = 0.2, inherit.aes = FALSE) +
    theme_few() + labs(x = "", y= "") +
    labs(title = mode) +
    theme(legend.position = "none", 
          axis.text = element_blank(), 
          axis.ticks = element_blank(),
          plot.margin = margin(0,0,0,0, "cm")  ,
          plot.title = element_text(size = 8,vjust = - 2, hjust = .02))
  
}
##### odtripfun

carMap <- ODtripMap(onlyCar, mode = "car", colour = myOrange)
bikeMap <- ODtripMap(onlyBike, mode = "bike", colour = myPurple)
ptMap <- ODtripMap(onlyPT, mode = "public transport", colour = myBlue)
walkMap <- ODtripMap(onlyWalk, mode = "walk", colour = myGreen)

# arrange all mode maps

library(patchwork)
p <- carMap + walkMap + bikeMap + ptMap
ggsave("odModeMap.png", plot = p, width = 12, height = 8, units = "cm")


##########################
## Accessibility Score  ##
##########################

#### join onlyMode dfs ####

onlyBike <- onlyBike %>% mutate(mode = "bike")
onlyWalk <- onlyWalk %>% mutate(mode = "walk")
onlyCar <- onlyCar %>% mutate(mode = "car")
onlyPT <- onlyPT %>% mutate(mode = "pt")
tripsByMode <- rbind(onlyBike, onlyWalk, onlyCar, onlyPT)
tripsByMode <- tripsByMode %>% mutate(tripTime = difftime(startTime,endTime,tz="GMT",units="secs"))

## NEXT - spatial join with OAs

# accessibility by mode/ accessibility by activity type

### home-work accessibility actstart == "work" & 

homeToWork <- 
  tripsByMode %>% filter(actstart == "work" & actend == "home") %>%        # use different filters for to get...
  select(person, endTime, startTime, tripNum, tripTime, mode, startX, startY) %>%    # ... different accessibility...
  st_set_geometry(NULL) %>%                                                         # ... scores. e.g. active travel modes.
  mutate(geom = sprintf("POINT(%s %s)", startX, startY)) %>% 
  st_as_sf(wkt = "geom", crs = 27700) %>% 
  st_intersection(OAs)

homeToWork %>% st_set_geometry(NULL) %>% group_by(mode) %>%  summarise(accessibility = mean(tripTime))

  homeToWork %>% 
  st_set_geometry(NULL) %>% 
  group_by(OA11CD) %>%  
  summarise(avgTripTime = mean(tripTime)) %>% 
  left_join(OAs) %>%
  st_as_sf() %>% mutate(avgTripTime = as.numeric(avgTripTime)) %>% 
  mutate(accessibilityScore = ntile(-avgTripTime, 5)) %>%             # ntile to bucket times into
  mapview(zcol = "accessibilityScore")                                # an accessibility score



rm(list = setdiff(ls(), c("homeToWork","OAs", "tripsByMode")))
