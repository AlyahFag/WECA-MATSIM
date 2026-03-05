
library(lubridate)
library(sf)
library(tmap)
library(tmaptools)

setwd("~/matsim/analysis")

########################
# load the events DF   #
########################
source("events/xml/WofE/eventsXMLtoDF.R")

event.enteredLink <- eventsDF %>% filter(type == "entered link") %>% janitor::remove_empty(which = "cols")


######################
# format as datetime #
######################
times <- event.enteredLink$time
times <- as.POSIXct(paste0("10-7-1980",times), format = "%d-%m-%Y %H:%M:%S")
linkEvent <- event.enteredLink %>% mutate(datetime = times)

#######################################
## violin plots of link flow by hour ##
#######################################
linkEvent <- linkEvent %>% mutate(hour = hour(datetime))

linkEventSummary <- linkEvent %>% group_by(hour, link) %>% count()

allLinks <- linkEvent %>% group_by(link) %>% count() %>% ungroup()
allLinks <- left_join(allLinks,linkEventSummary, by = "link") %>% 
  rename(dayTraffic = n.x, hourTraffic = n.y)

allLinks <- allLinks %>% 
  mutate(hourChar = factor(as.character(hour), levels = c("6","7","8","9","10","11","12","13","14","15","16","17","18","19","20","21","22","23")))

#chart

allLinks %>% ggplot(aes(x=hour, y=hourTraffic, fill = hourChar, color= hourChar)) +
  geom_violin(width=2, size=0.6) +
  scale_x_discrete(labels = c("2","10"))+
  scale_y_continuous(breaks = c(0,2,4,6,8,10))+
  scale_fill_viridis(discrete=TRUE, direction = -1, begin = 0.3) +
  scale_color_viridis(discrete=TRUE, direction = -1, begin = 0.3) +
  xlab("hour of day") +
  ylab("link flow rate (vehicles/hour)")+
  theme_modern_rc()+
  theme(legend.position="none", axis.text = element_text(size = .5)) +
  scale_x_reverse()+
  scale_x_discrete(limits=c(6:23))+
  coord_flip()

ggsave("output/linkViolin.png", width = 10, height = 6)
  
#######################################
## plot of high capacity flows - day ##
#######################################
setwd("~/matsim/dataPrep/network/shp")
linkStrings <- st_read("links15DEC.shp")
setwd("~/matsim/dataPrep/population/shp/boundaries")
WofEbounds <- st_read("WofE_polygon.shp")
myAreaBounds <- st_read("myArea.shp")
setwd("~/matsim/analysis")

linkEvent <- linkEvent %>% mutate(hour = hour(datetime))

linkEventSummary <- linkEvent %>% group_by(link) %>% count() %>% rename(ID = link)

linkDailyTraffic <- left_join(linkEventSummary, linkStrings) %>% st_as_sf()


WofEtraffic <- tm_shape(WofEbounds) + tm_fill()
WofEtraffic <- WofEtraffic + tm_shape(linkDailyTraffic) + tm_lines(col = "n")
 
tmap_save(WofEtraffic, "output/myMap.html")

########################################
## plot of high capacity flows - hour ##
########################################
setwd("~/matsim/dataPrep/network/shp")               # load the shp files 
linkStrings <- st_read("links15DEC.shp")             # links shp
setwd("~/matsim/dataPrep/population/shp/boundaries")
WofEbounds <- st_read("WofE_polygon.shp")            # area boundary shp 
myAreaBounds <- st_read("myArea.shp")                # another area boundary shp
setwd("~/matsim/analysis")

# count how may cars are on each link in each hour
linkEvent <- linkEvent %>% mutate(hour = hour(datetime))
linkEventSummary <- linkEvent %>% group_by(link, hour) %>% count() %>% rename(ID = link)

# join geom data onto each link
linkDailyTraffic <- left_join(linkEventSummary, linkStrings) %>% st_as_sf()
linkDailyTraffic <- linkDailyTraffic %>% select(ID, hour, n)

# function to create facet map
trafficFlowMap <- function(df, boundary) {
  trafficFlows <- tm_shape(boundary) + tm_fill()
  trafficFlows <- trafficFlows + tm_shape(df) + tm_lines(col = "n") + tm_facets(by="hour", as.layers = TRUE)
}

hourMaps <- trafficFlowMap(linkDailyTraffic, myAreaBounds)


tmap_save(hourMaps, "output/myMap.png") 
