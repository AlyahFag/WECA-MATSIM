# create dummy gtfs data for testing

line <- c("line_1", "line_2", "line_3")
agency <- c("001","001","002")
type <- c(3,3,3)

dummyLines <- data.frame(line,agency,type)


stop <- sprintf("stopID%03d", 10:18)
arrivalOffset <- rep(c(2,4,6), time=3)
departureOffset <- rep(c(2,4,6), time=3)

dummyStops <- data.frame(line = rep(line,each=3), stop, arrivalOffset, departureOffset)

rm(line,agency,type,stop,arrivalOffset,departureOffset)

sink("txt/dummy.txt")

for (k in 1:3)  {
  for (l in 1:2)  {
    for (j in 1:4)  {
      if(j == k)      {
    
    cat(paste("k =", k, "l= ",l,"j =",j, "\n"))
      }
    }
  }
}


sink()


stops <- oneStops
##################################
##################################
##################################

sink("txt/testXML.txt")

cat("<transitSchedule>","\n")
cat("   <transitStops>","\n")
for (i in 1:nrow(stops)){
  
  cat(paste0("     <stopFacility ", "id=\"", stops$stop_id[i], 
                                    "\" x=\"", stops$X[i], 
                                    "\" y=\"", stops$Y[i], 
                                    "\" linkRefId=\"", stops$linkRefId[i],
                                    "\" name=\"", stops$stop_name[i],
                                    "\" isBlocking=\"", "\"false\""), 
                                    "/>","\n")
 
} #end of stops for loop


cat("   </transitStops>","\n") #close transitStops
sink()
sink("txt/testXML.txt", append = TRUE)


routes <- oneRoutes
services <- oneServices
stopTimes <- oneStopTimes
departures <- oneDepartures


  for (j in 1:nrow(routes)){ 
  
  cat( paste0("    <transitLine id=\"", routes$route_id[j],"/>","\n") )
  
  cat( paste0("      <attributes>","\n") )
  cat( paste0("        <attribute", "name=\"gtfs_agency_id\"", "class=\"java.lang.String\">"), routes$agency_id[j],"</attribute>","\n")
  cat( paste0("        <attribute", "name=\"gtfs_route_short_name\"", "class=\"java.lang.String\">"), routes$route_short_name[j],"</attribute>","\n")
  cat( paste0("        <attribute", "name=\"gtfs_route_type\"", "class=\"java.lang.String\">"), routes$route_type[j],"</attribute>","\n")
  cat( paste0("      </attributes>","\n") ) #close attributes
  
        m <- 1
        while (m <=nrow(services) ) {
        if (services$route_id[m] == routes$route_id[j]){
        cat( paste0( "      <transitRoute ", "id=\"", services$service_id2[m], "/>","\n") )
        cat( paste0("        <transportMode>bus</attribute>","\n") ) 
        cat("        <routeProfile>","\n")
        }
        
            k <- 1
            while (k <= nrow( stopTimes ) ) {
            if (stopTimes$service_id2[k] == services$service_id2[m]){
            cat(paste0("             <stop ", 
                      "refId=\"", stopTimes$stop_id[k], 
                      "\" arrivalOffset=\"", stopTimes$arrivalOffset[k], 
                      "\" departureOffset=\"", stopTimes$departureOffset[k], 
                      "\" awaitDeparture=\"", "\"true\""), 
                      "/>","\n")
            cat("       </routeProfile>","\n")
            
            cat("       <route>","\n")
            for (n in 1:nrow( stopTimes ) ) {
              if (stopTimes$service_id2[n] == services$service_id2[m]){
                cat(paste0("     <link ", "refId=\"", stopTimes$linkRefId[n] ), 
                    "/>","\n")
              }
            }
            cat("       </route>","\n") #close route
            k <- k+1
          }
        }
        m <- m+1
        }
        
        j <- j+1
        }
sink()

##########################################################  

### USING TIDYVERSE METHOD

sink("txt/testTidyXML.txt")

a <- sample(LETTERS,5)
b <- sample(1:5,5,replace = TRUE)
big <- data.frame(a,b)

c <- sample(letters,20)
d <- round(runif(20,1,5),0)
lil <- data.frame(c,d)

e <- sample(c("big","lil"),8, replace = TRUE)
f <- round(runif(8,3,8),0)
mid <- data.frame(e,f)

for (i in 1:nrow(big))  {
  cat(paste("This is my LETTER =", big$a[i], "\n"))
  
  lil2 <- lil %>% filter(d == big$b[i])
  
  for (j in 1:nrow(lil2))  {
    #for (k in 1:nrow(mid))  {
      #if(j == k)      {
        
        #cat(paste("LETTER =", big$a[i], "\n"))
        cat(paste("letter = ",lil2$c[j], "\n"))
        #cat(paste("mid =",mid$f[k], "\n"))
      #}
    #}
  }
}

sink()

############# ARCHIVE ##############
  while (m <= nrow( services ) ) {
    
    if (services$route_id[m] == routes$route_id[j]){
      cat( paste0( "     <transitRoute ", "id=\"", services$service_id2[m], "/>","\n") )
    }
    cat( paste0("        <transportMode>bus</attribute>","\n") )  
    
    
    cat("       <routeProfile>","\n")
        for (k in 1:nrow( stopTimes ) ) {
          if (stopTimes$service_id2[k] == services$service_id2[m]){
            cat(paste0("     <stop ", "refId=\"", stopTimes$stop_id[k], 
                     "\" arrivalOffset=\"", stopTimes$arrivalOffset[k], 
                     "\" departureOffset=\"", stopTimes$departureOffset[k], 
                     "\" awaitDeparture=\"", "\"true\""), 
              "/>","\n")
          }
        }
    cat("       </routeProfile>","\n") #close routeProfile
      
    cat("       <route>","\n")
      for (n in 1:nrow( stopTimes ) ) {
        if (stopTimes$service_id2[n] == services$service_id2[m]){
          cat(paste0("     <link ", "refId=\"", stopTimes$linkRefId[n] ), 
              "/>","\n")
        }
      }
    cat("       </route>","\n") #close route
      
    cat("       <departures>","\n")
      for (p in 1:nrow( departures ) ) {
        if (departures$service_id[p] == services$service_id[m]){
          cat(paste0("     <departure ", "id=\"", departures$trip_id[p] ), 
              "/>","\n")
          ptXMLtree$addTag("departure" , attrs = c(id= stopTimes$trip_id[p], departureTime= "00a", vehicleRefId = "pt_veh1"), close = TRUE)
        }
      } 
    cat("       </departures>","\n") #close departures
    
    cat("       </transitRoute>","\n")  
      
      
      m <- m+1
    }
  }
  
  j <- j+1
}
sink()
  
  
  ptXMLtree$closeTag() #close transitLine
  
  j <- j+1
}








# Start writing to an output file
sink('txt/analysis-output.txt')

set.seed(12345)
x <-rnorm(10,10,1)
y <-rnorm(10,11,1)
# Do some stuff here
cat(sprintf("x has %d elements:\n", length(x)))
print(x)
cat("y =", y, "\n")

cat("=============================\n")
cat("T-test between x and y\n")
cat("=============================\n")
t.test(x,y)

# Stop writing to the file
sink()









