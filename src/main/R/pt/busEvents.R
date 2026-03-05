#### analysis of bus events ####

#### load events DF ####
# hopefully there is a .rdata file created after running the eventsXMLtoDF script
# possibly load with: load(eventsDF = "eventsDF.rdata")

### load bus stop data ###
# C:\Users\tomal\Documents\matsim\pt
# load("~/matsim/pt/bus6and7env.RData") ## only need the stops df from this lot
stops <- readRDS("~/matsim/analysis/events/xml/bus6or7/4bph/stops_6and7.RData")
load("~/matsim/analysis/events/xml/bus6or7/6bph/eventsDF.rdata")

# filter out all other events
event.PersonEntersVehicle <- eventsDF %>% filter(type == "PersonEntersVehicle") %>% janitor::remove_empty(which = "cols")
event.TransitDriverStarts <- eventsDF %>% filter(type == "TransitDriverStarts") %>% janitor::remove_empty(which = "cols")
event.VehicleArrivesAtFacility <- eventsDF %>% filter(type == "VehicleArrivesAtFacility") %>% janitor::remove_empty(which = "cols")
event.VehicleDepartsAtFacility <- eventsDF %>% filter(type == "VehicleDepartsAtFacility") %>% janitor::remove_empty(which = "cols")
event.actstart <- eventsDF %>% filter(type == "actstart") %>% janitor::remove_empty(which = "cols")

# get route number and description
event.TransitDriverStarts <- event.TransitDriverStarts %>% mutate(routeDescription = str_sub(transitRouteId, 6, -3) ) %>% 
  mutate(routeDescription = str_replace(routeDescription, "[:digit:]{3}", ""))

# filter actStart to get only pt interactions
event.PTinteractions <- event.actstart %>% filter(actType == "pt interaction")

# join TransitDriverStarts to PersonEntersVehicle to get busBoarding events

event.BusBoarding <- event.PersonEntersVehicle %>% 
  inner_join(event.TransitDriverStarts %>% select(-time, -type), by = c("vehicle" = "vehicleId"))

event.PTinteractions <- event.PTinteractions %>% left_join(stops, by = c("link"="linkRefId"))

# rm(list=setdiff(ls(), c("event.BusBoarding", "event.PTinteractions")) )

# remove bus driver boarding vehicle
event.BusBoarding <- event.BusBoarding %>% filter(!str_detect(person, '^pt_bus'))


## using event.BusBoarding, event.VehicleDepartsAtFacility and event.VehicleArrivesAtFacility
## I need to get the agents who board at each facility

## create a new column in events.BusBoarding which tells me which facility the vehicle is at.
## intermediate object: vehicle, facility, arrivalTime, departureTime, **interval**
## join this object to busBoarding by time = **interval**

event.BusAtFacility <- left_join(event.VehicleArrivesAtFacility %>% select(arrTime = time, vehicle, facility),
                                 event.VehicleDepartsAtFacility %>% select(depTime = time, vehicle, facility),
                                 by = c("vehicle", "facility"))


event.BusBoarding <- event.BusBoarding %>% 
  left_join(event.BusAtFacility, by = "vehicle") %>%                        # joins all bus stops that vehicle calls at
  filter(as_hms(time)>=as_hms(arrTime) & as_hms(time) <= as_hms(depTime))   # then filters for bus stop in correct time period

















