
setwd("~/matsim/pt/rds")


# Restore the object
masterDepartures <- readRDS(file = "rds/masterDepartures.rds")
masterPathLinks <- readRDS(file = "rds/masterPathLinks.rds")
masterStopTimes <- readRDS(file = "rds/masterStopTimes.rds")
masterServices <- readRDS(file = "rds/masterServices.rds")
masterRoutes <- readRDS(file = "rds/masterRoutes.rds")
masterStops <- readRDS(file = "rds/masterStops.rds")
masterTrips <- readRDS(file = "rds/masterTrips.rds")

masterDepartures <- readRDS(file = "rds/yDepartures.rds")
masterPathLinks <- readRDS(file = "rds/yPathLinks.rds")
masterStopTimes <- readRDS(file = "rds/yStopTimes.rds")
masterServices <- readRDS(file = "rds/yServices.rds")
masterRoutes <- readRDS(file = "rds/yRoutes.rds")
masterStops <- readRDS(file = "rds/yStops.rds")
masterTrips <- readRDS(file = "rds/yTrips.rds")

masterDepartures <- rbind(masterDepartures, departures)
masterPathLinks <- rbind(masterPathLinks, pathLinks)
masterStopTimes <- rbind(masterStopTimes, stopTimes)
masterServices <- rbind(masterServices, services)
masterRoutes <- rbind(masterRoutes, routes)
masterStops <- rbind(masterStops, stops) %>% unique()
masterTrips <- rbind(masterTrips, trips) %>% unique()

# Save an object to a file
saveRDS(masterDepartures, file = "C:/Users/tomal/Documents/matsim/pt/rds/masterDepartures.rds")
saveRDS(masterPathLinks, file = "C:/Users/tomal/Documents/matsim/pt/rds/masterPathLinks.rds")
saveRDS(masterStopTimes, file = "C:/Users/tomal/Documents/matsim/pt/rds/masterStopTimes.rds")
saveRDS(masterServices, file = "C:/Users/tomal/Documents/matsim/pt/rds/masterServices.rds")
saveRDS(masterRoutes, file = "C:/Users/tomal/Documents/matsim/pt/rds/masterRoutes.rds")
saveRDS(masterStops, file = "C:/Users/tomal/Documents/matsim/pt/rds/masterStops.rds")
saveRDS(masterTrips, file = "C:/Users/tomal/Documents/matsim/pt/rds/masterTrips.rds")


masterDepartures <- rbind(masterDepartures, departures)
masterPathLinks <- rbind(masterPathLinks, pathLinks)
masterStopTimes <- rbind(masterStopTimes, stopTimes)
masterServices <- rbind(masterServices, services)
masterRoutes <- rbind(masterRoutes, routes)
masterStops <- rbind(masterStops, stops) %>% unique()
masterTrips <- rbind(masterTrips, trips) %>% unique()

saveRDS(masterDepartures, file = "C:/Users/tomal/Documents/matsim/pt/rds/yDepartures.rds")
saveRDS(masterPathLinks, file = "C:/Users/tomal/Documents/matsim/pt/rds/yPathLinks.rds")
saveRDS(masterStopTimes, file = "C:/Users/tomal/Documents/matsim/pt/rds/yStopTimes.rds")
saveRDS(masterServices, file = "C:/Users/tomal/Documents/matsim/pt/rds/yServices.rds")
saveRDS(masterRoutes, file = "C:/Users/tomal/Documents/matsim/pt/rds/yRoutes.rds")
saveRDS(masterStops, file = "C:/Users/tomal/Documents/matsim/pt/rds/yStops.rds")
saveRDS(masterTrips, file = "C:/Users/tomal/Documents/matsim/pt/rds/yTrips.rds")
#masterDepartures <- departures
#masterPathLinks <- pathLinks
#masterStopTimes <- stopTimes
#masterServices <- services
#masterRoutes <- routes
#masterStops <- stops


