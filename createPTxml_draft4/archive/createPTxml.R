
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

while (j <= nrow(routes)){

ptXMLtree$addTag("transitLine", close = FALSE, attrs = c(id = dummyLines$line[j]))

ptXMLtree$addTag("attributes", close = FALSE)
ptXMLtree$addTag("attribute", attrs = c(name="gtfs_agency_id", class="java.lang.String"), dummyLines$agency[j],close = TRUE)
ptXMLtree$addTag("attribute", attrs = c(name="gtfs_route_short_name", class="java.lang.String"), dummyLines$line[j],close = TRUE)
ptXMLtree$addTag("attribute", attrs = c(name="gtfs_route_type", class="java.lang.String"), dummyLines$type[j],close = TRUE)

ptXMLtree$closeTag() #close attributes


ptXMLtree$addTag("transitRoute", attrs = c(id= dummyLines$line[j]), close = FALSE)
ptXMLtree$addTag("transportMode", "bus", close = TRUE)

ptXMLtree$addTag("routeProfile", close = FALSE)
for (k in 1:nrow( dummyStops ) ) {
  if (dummyStops$line[k] == dummyLines$line[j]){
ptXMLtree$addTag("stop", attrs = c(refId= dummyStops$stop[k], arrivalOffset= dummyStops$arrivalOffset[k], departureOffset= dummyStops$departureOffset[k], awaitDeparture="true"), close = TRUE)
  }
}
ptXMLtree$closeTag() #close routeProfile

ptXMLtree$addTag("route", close = FALSE)
for (m in 1:nrow( dummyStops ) ) {
  if (dummyStops$line[m] == dummyLines$line[j]){
ptXMLtree$addTag("link" , attrs = c(refId= dummyStops$arrivalOffset[m]), close = TRUE)
  }
}  
ptXMLtree$closeTag() #close route

ptXMLtree$addTag("departures", close = FALSE)
for (n in 1:nrow( dummyStops ) ) {
  if (dummyStops$line[n] == dummyLines$line[j]){
ptXMLtree$addTag("departure" , attrs = c(id= dummyStops$stop[n], departureTime= "00a", vehicleRefId = "pt_veh1"), close = TRUE)
  }
} 
ptXMLtree$closeTag() #close departures

ptXMLtree$closeTag() #close transitRoute



ptXMLtree$closeTag() #close transitLine

j <- j+1
}

ptXMLtree$closeTag() #close transitSchedule

saveXML(ptXML, file="xml/ptSchedule1.xml", doctype = popDoctype, prefix = "<!-- This is an alternative prefix -->", indent = TRUE)

print(ptXML)
