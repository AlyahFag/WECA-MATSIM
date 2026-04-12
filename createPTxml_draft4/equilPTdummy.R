### create a dummy transit schedule  ###

### for use with the EQUIL scenario  ###

#### 1 #### make stops DF

stop_id <- c("stop_001", "stop_002")
X <- c(-24500, 9500)
Y <- c(0,0)
linkRefId <- c(1,20)
name <- c("homeStop", "workStop")

stops <- data.frame(stop_id,X,Y,linkRefId,name)
rm(stop_id,X,Y,linkRefId,name)

#### 2 #### make routes df

route_id <- c("bus1")
agency_id <- c("busCo")
route_short_name <- c("one")
route_type <- 3

routes <- tibble(route_id, agency_id, route_short_name, route_type)
rm(agency_id, route_short_name, route_type)

#### 3 #### make services df

service_id <- c("service1", "service1")
service_id3 <- c("service1_1", "service1_2")

services <- tibble(route_id , service_id , service_id3 )
rm(route_id, service_id, service_id3)

#### 4 #### make stopTimes df

stop_id <- c("stop_001", "stop_002", "stop_002", "stop_001")
stop_sequence <- c(0,1,0,1)
arrival_time <- c("06:00:00", "06:05:00", "07:00:00", "07:05:00")
departure_time <- c("06:10:00", "06:15:00", "07:10:00", "07:15:00")
arrivalOffset <- c("00:00:00", "00:05:00", "00:00:00", "00:05:00")
departureOffset <- c("00:00:00", "00:05:00", "00:00:00", "00:05:00")
service_id3 <- c("service1_1", "service1_1", "service1_2", "service1_2")

stopTimes <- tibble(stop_id, service_id3, stop_sequence, arrival_time, departure_time, arrivalOffset, departureOffset)
rm(stop_id, stop_sequence, arrival_time, departure_time, arrivalOffset, departureOffset)

#### 5 #### make pathLinks df


ID <- c(1,6,15,20,20,21,22,23,1)
stop_sequence <- c(0,1,2,3,0,1,2,3,4)
service_id3 <- c("service1_1", "service1_1", "service1_1" , "service1_1", 
                 "service1_2", "service1_2", "service1_2", "service1_2", "service1_2")
pathLinks <- tibble(ID, service_id3, stop_sequence)
rm(ID, stop_sequence)


#### 6 #### make departures df

trip_id <- c("101", "102", "103", "104", "105", "106", 
             "201", "202","203", "204", "205", "206")
service_id3 <- c("service1_1", "service1_1", "service1_1", "service1_1", "service1_1", "service1_1",
                 "service1_2", "service1_2", "service1_2", "service1_2", "service1_2", "service1_2")
departure_time <- c("06:00:00", "06:05:00", "06:10:00", "06:15:00", "06:20:00", "06:20:00",
                    "10:00:00", "10:10:00", "10:15:00", "10:30:00", "10:35:00", "10:40:00")
vehicle <- c("bus101", "bus102", "bus103", "bus104", "bus105", "bus106",
             "bus101", "bus102", "bus103", "bus104", "bus105", "bus106")
departures <- tibble(trip_id,service_id3, departure_time, vehicle)

rm(trip_id, departure_time, vehicle)

### 7

source("rScript/makePTxml.R")




