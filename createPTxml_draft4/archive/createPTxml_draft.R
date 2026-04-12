#### SETUP                         ####
setwd("~/matsim/pt")

library(XML)

# helper functions
source('~/matsim/pt/rScript/formatGTFS.R')

#### create XML tree        ####

ptXMLtree <- xmlTree()

ptXML <- ptXMLtree$addTag("transitSchedule", close = FALSE)

ptXMLtree$addTag("transitStops", close = FALSE)

stops <- oneStops  # stops on One route only (comment out for all stops)

for (i in 1:nrow(stops)){
  
  ptXMLtree$addTag("stopFacility", close=FALSE, attrs = c(id= stops$stop_id[i], 
                                                          x= stops$X[i], 
                                                          y= stops$Y[i], 
                                                          linkRefId= stops$linkRefId[i],
                                                          name= stops$stop_name[i],
                                                          isBlocking= "false"))
  
  ptXMLtree$closeTag() #close stopFacility
  
}

ptXMLtree$closeTag() #close transitStops

j <- 1

routes <- oneRoutes
services <- oneServices
stopTimes <- oneStopTimes
departures <- oneDepartures

while (j <= nrow(routes)){ 
  
  ptXMLtree$addTag("transitLine", close = FALSE, attrs = c(id = routes$route_id[j]))
  
  ptXMLtree$addTag("attributes", close = FALSE)
  ptXMLtree$addTag("attribute", attrs = c(name="gtfs_agency_id", class="java.lang.String"), routes$agency_id[j],close = TRUE)
  ptXMLtree$addTag("attribute", attrs = c(name="gtfs_route_short_name", class="java.lang.String"), routes$route_short_name[j],close = TRUE)
  ptXMLtree$addTag("attribute", attrs = c(name="gtfs_route_type", class="java.lang.String"), routes$route_type[j],close = TRUE)
  
  ptXMLtree$closeTag() #close attributes
  
  
  while (m <= nrow( services ) ) {
    
    if (services$route_id[m] == routes$route_id[j]){
  ptXMLtree$addTag("transitRoute", attrs = c(id = services$service_id2[m]), close = FALSE)
  ptXMLtree$addTag("transportMode", "bus", close = TRUE)
  
  ptXMLtree$addTag("routeProfile", close = FALSE)
  for (k in 1:nrow( stopTimes ) ) {
    if (stopTimes$service_id2[k] == services$service_id2[m]){
      ptXMLtree$addTag("stop", attrs = c(refId= stopTimes$stop_id[k], arrivalOffset= stopTimes$arrivalOffset[k], departureOffset= stopTimes$departureOffset[k], awaitDeparture="true"), close = TRUE)
    }
  }
  ptXMLtree$closeTag() #close routeProfile
  
  ptXMLtree$addTag("route", close = FALSE)
  for (n in 1:nrow( stopTimes ) ) {
    if (stopTimes$service_id2[n] == services$service_id2[m]){
      ptXMLtree$addTag("link" , attrs = c(refId= stopTimes$linkRefId[n]), close = TRUE)
    }
  }  
  ptXMLtree$closeTag() #close routeProfile
  
  
  ptXMLtree$addTag("departures", close = FALSE)
  for (p in 1:nrow( departures ) ) {
    if (departures$service_id[p] == services$service_id[m]){
      ptXMLtree$addTag("departure" , attrs = c(id= stopTimes$trip_id[p], departureTime= "00a", vehicleRefId = "pt_veh1"), close = TRUE)
    }
  } 
  ptXMLtree$closeTag() #close departures
  
  ptXMLtree$closeTag() #close transitRoute
  
  m <- m+1
    }
  }
  
  
  ptXMLtree$closeTag() #close transitLine
  
  j <- j+1
}

ptXMLtree$closeTag() #close transitSchedule

saveXML(ptXML, file="xml/ptSchedule2.xml", doctype = popDoctype, prefix = "<!-- This is an alternative prefix -->", indent = TRUE)

print(ptXML)