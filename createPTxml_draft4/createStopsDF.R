#############################################
#########                     ###############
#########    createStopsDF    ###############
#########                     ###############
#############################################

## script creates a df for every bus stop, ##
## containig variables from naptan stop    ##
## data. This is then joined onto network  ##
## links data using a spatial join to      ##
## find closest link heading in the same   ##
## direction. Df is saved for use in PT    ##
## scripts due to time taken to run.       ##

#### SETUP                         ####


library(readr)
library(tidyverse)
library(sf)

source('~/matsim/pt/rScript/makeNetwork.R')
source('~/matsim/pt/rScript/sfc_as_cols.R')
setwd("~/matsim/pt")
#### IMPORTING ####

#import naptan stop data from 
# https://naptan.app.dft.gov.uk/DataRequest/Naptan.ashx?format=csv&LA=010|017|018|019
# local authority codes 010 - BCC, 017 - SGC, 018 - B&NES, 019 - NSC
tic("time to do this.....: ")

naptan010 <- read_csv("naptan/NaPTAN010csv/stops.csv", col_names = TRUE)
naptan017 <- read_csv("naptan/NaPTAN017csv/stops.csv", col_names = TRUE)
naptan018 <- read_csv("naptan/NaPTAN018csv/stops.csv", col_names = TRUE)
naptan019 <- read_csv("naptan/NaPTAN019csv/stops.csv", col_names = TRUE)

naptan <- rbind(naptan010,naptan017,naptan018,naptan019)
rm(naptan010,naptan017,naptan018,naptan019)

#### EDITING ########
# initial edit of naptan stops and convert to sf
naptan <- naptan %>%  select(stop_id = ATCOCode, bearing = Bearing, X = Easting, Y = Northing, name = CommonName)
naptan <- st_as_sf(naptan, coords = c("X", "Y"), crs = 27700 )
naptan <- sfc_as_cols(naptan)

naptanNA <- naptan %>% filter(is.na(bearing))  ## no bearing
naptan <- naptan %>% filter(!is.na(bearing))

#naptan <- naptan %>% sample_n(10)

#### LINKS EDIT ####
# links have been created in makeNetwork.R and have been offset to nearside
links <- network_links %>% select(ID, fromID = Nfrom , toID = Nto, compass)

#### add nearest link to stops WITHOUT bearing  ######

nearestLink <- st_nearest_feature(naptanNA, links)
nearestLink <- links[nearestLink,]
naptanNA <- cbind(naptanNA, nearestLink) # not sure if link is heading in right direction
naptanNA <- naptanNA %>% select(stop_id, ID, fromID, toID, name, X, Y) %>% rename(linkRefId = ID)

  #########################################################
  #                                                       #
  #  NB - IT TAKES APPROX. 1h 15mins TO RUN THIS SCRIPT   #
  #                                                       #
  #########################################################

#### add nearest link to stops WITH bearing  ######
naptanStops <- tibble()

for(i in 1:nrow(naptan)){
  
  rightDir_links <- links
  testN <- naptan$bearing[i] == "N"
  testNE <- naptan$bearing[i] == "NE"
  testNW <- naptan$bearing[i] == "NW"
  testS <- naptan$bearing[i] == "S"
  testSE <- naptan$bearing[i] == "SE"
  testSW <- naptan$bearing[i] == "SW"
  testE <- naptan$bearing[i] == "E"
  testW <- naptan$bearing[i] == "W"
  
  if(testN) { rightDir_links <- rightDir_links  %>% 
    filter(compass == "N" | compass == "NE" | compass == "NW") }
  
  if(testNE) { rightDir_links <- rightDir_links  %>% 
    filter(compass == "N" | compass == "NE" | compass == "E") }
  
  if(testNW) { rightDir_links <- rightDir_links  %>% 
    filter(compass == "N" | compass == "NW" | compass == "W") }
  
  if(testS) { rightDir_links <- rightDir_links  %>% 
    filter(compass == "S" | compass == "SE" | compass == "SW") }
  
  if(testSE) { rightDir_links <- rightDir_links  %>% 
    filter(compass == "S" | compass == "SE" | compass == "E") }
  
  if(testSW) { rightDir_links <- rightDir_links  %>% 
    filter(compass == "S" | compass == "W" | compass == "SW") }
  
  if(testE) { rightDir_links <- rightDir_links  %>% 
    filter(compass == "E" | compass == "SE" | compass == "NE") }
  
  if(testW) { rightDir_links <- rightDir_links  %>% 
    filter(compass == "W" | compass == "NW" | compass == "SW") }
  
  nearestLink <- st_nearest_feature(naptan[i,], rightDir_links)
  nearestLink <- rightDir_links[nearestLink,]
  newStop <- cbind(naptan[i,], nearestLink) # not sure if link is heading in right direction
  newStop <- newStop %>% select(stop_id, ID, fromID, toID, name, X, Y) %>% rename(linkRefId = ID)
  
  naptanStops <- rbind(naptanStops, newStop)
  
}

naptanStops <- rbind(naptanNA, naptanStops)

# edit some individual stops:
#### Jubilee Crescent 0170SGA10043 
naptanStops[naptanStops$stop_id=="0170SGA10043", "linkRefId"] <- "L0HU9L"
naptanStops[naptanStops$stop_id=="0170SGA10043", "fromID"] <- "N0GV6Y"
naptanStops[naptanStops$stop_id=="0170SGA10043", "toID"] <- "N08FXR"

naptanStops[naptanStops$stop_id=="0170SGA10050", "linkRefId"] <- "L6M104"
naptanStops[naptanStops$stop_id=="0170SGA10050", "fromID"] <- "N6M102"
naptanStops[naptanStops$stop_id=="0170SGA10050", "toID"] <- "N6M103"

naptanStops[naptanStops$stop_id=="0170SGB20387", "toID"] <- "NMP101"

naptanStops[naptanStops$stop_id=="0170SGA20039", "toID"] <- "NMP101"

#### Tyning Road, Saltford 0180BAC30673 
naptanStops[naptanStops$stop_id=="0180BAC30673", "linkRefId"] <- "L0MV3U"
naptanStops[naptanStops$stop_id=="0180BAC30673", "fromID"] <- "N0G3MT"
naptanStops[naptanStops$stop_id=="0180BAC30673", "toID"] <- "N0ZAE7"

#### Bus Station, Bristol
naptanStops[naptanStops$stop_id=="01000053203", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053203", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053203", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053204", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053204", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053204", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053205", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053205", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053205", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053206", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053206", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053206", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053207", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053207", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053207", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053208", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053208", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053208", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053209", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053209", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053209", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053210", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053210", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053210", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053211", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053211", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053211", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053212", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053212", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053212", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053214", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053214", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053214", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053216", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053216", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053216", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053217", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053217", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053217", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053218", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053218", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053218", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053219", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053219", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053219", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053220", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053220", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053220", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053221", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053221", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053221", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053222", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053222", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053222", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="01000053223", "linkRefId"] <- "LXP101"
naptanStops[naptanStops$stop_id=="01000053223", "fromID"] <- "N0J94H"
naptanStops[naptanStops$stop_id=="01000053223", "toID"] <- "N0LHUQ"

naptanStops[naptanStops$stop_id=="0100BRP90354", "linkRefId"] <- "L0AXET"
naptanStops[naptanStops$stop_id=="0100BRP90354", "fromID"] <- "N0GAK1"
naptanStops[naptanStops$stop_id=="0100BRP90354", "toID"] <- "N0WU2C"


naptanStops[naptanStops$stop_id=="0100BRA10811", "linkRefId"] <- "L06N5N"
naptanStops[naptanStops$stop_id=="0100BRA10811", "fromID"] <- "N0WHB0"
naptanStops[naptanStops$stop_id=="0100BRA10811", "toID"] <- "N0APAX"

naptanStops[naptanStops$stop_id=="010000002", "linkRefId"] <- "L0BB72"
naptanStops[naptanStops$stop_id=="010000002", "fromID"] <- "N0APAX"
naptanStops[naptanStops$stop_id=="010000002", "toID"] <- "N0WHB0"


#### Bus Station, Cribbs Causeway
naptanStops[naptanStops$stop_id=="0170SGP90851", "linkRefId"] <- "LWM121"
naptanStops[naptanStops$stop_id=="0170SGP90851", "fromID"] <- "N05KTA"
naptanStops[naptanStops$stop_id=="0170SGP90851", "toID"] <- "NWM121"

naptanStops[naptanStops$stop_id=="0170SGP90852", "linkRefId"] <- "LWM121"
naptanStops[naptanStops$stop_id=="0170SGP90852", "fromID"] <- "N05KTA"
naptanStops[naptanStops$stop_id=="0170SGP90852", "toID"] <- "NWM121"

naptanStops[naptanStops$stop_id=="0170SGP90853", "linkRefId"] <- "LWM121"
naptanStops[naptanStops$stop_id=="0170SGP90853", "fromID"] <- "N05KTA"
naptanStops[naptanStops$stop_id=="0170SGP90853", "toID"] <- "NWM121"

naptanStops[naptanStops$stop_id=="0170SGP90854", "linkRefId"] <- "LWM121"
naptanStops[naptanStops$stop_id=="0170SGP90854", "fromID"] <- "N05KTA"
naptanStops[naptanStops$stop_id=="0170SGP90854", "toID"] <- "NWM121"

naptanStops[naptanStops$stop_id=="0170SGP90855", "linkRefId"] <- "LWM121"
naptanStops[naptanStops$stop_id=="0170SGP90855", "fromID"] <- "N05KTA"
naptanStops[naptanStops$stop_id=="0170SGP90855", "toID"] <- "NWM121"

naptanStops[naptanStops$stop_id=="0170SGP90856", "linkRefId"] <- "LWM121"
naptanStops[naptanStops$stop_id=="0170SGP90856", "fromID"] <- "N05KTA"
naptanStops[naptanStops$stop_id=="0170SGP90856", "toID"] <- "NWM121"

naptanStops[naptanStops$stop_id=="0170SGP90857", "linkRefId"] <- "LWM121"
naptanStops[naptanStops$stop_id=="0170SGP90857", "fromID"] <- "N05KTA"
naptanStops[naptanStops$stop_id=="0170SGP90857", "toID"] <- "NWM121"

naptanStops[naptanStops$stop_id=="0170SGP90858", "linkRefId"] <- "LWM121"
naptanStops[naptanStops$stop_id=="0170SGP90858", "fromID"] <- "N05KTA"
naptanStops[naptanStops$stop_id=="0170SGP90858", "toID"] <- "NWM121"


naptanStops[naptanStops$stop_id=="0170SGP90860", "linkRefId"] <- "LYP102"
naptanStops[naptanStops$stop_id=="0170SGP90860", "fromID"] <- "NYP101"
naptanStops[naptanStops$stop_id=="0170SGP90860", "toID"] <- "NYP102"

### Bath Bus Station  ###
naptanStops[naptanStops$stop_id=="0180BAA01319", "linkRefId"] <- "LXP102"
naptanStops[naptanStops$stop_id=="0180BAA01319", "fromID"] <- "N0148M"
naptanStops[naptanStops$stop_id=="0180BAA01319", "toID"] <- "NXP101"

naptanStops[naptanStops$stop_id=="0180BAA01320", "linkRefId"] <- "LXP102"
naptanStops[naptanStops$stop_id=="0180BAA01320", "fromID"] <- "N0148M"
naptanStops[naptanStops$stop_id=="0180BAA01320", "toID"] <- "NXP101"

naptanStops[naptanStops$stop_id=="0180BAA01321", "linkRefId"] <- "LXP102"
naptanStops[naptanStops$stop_id=="0180BAA01321", "fromID"] <- "N0148M"
naptanStops[naptanStops$stop_id=="0180BAA01321", "toID"] <- "NXP101"

naptanStops[naptanStops$stop_id=="0180BAA01322", "linkRefId"] <- "LXP102"
naptanStops[naptanStops$stop_id=="0180BAA01322", "fromID"] <- "N0148M"
naptanStops[naptanStops$stop_id=="0180BAA01322", "toID"] <- "NXP101"

naptanStops[naptanStops$stop_id=="0180BAA01323", "linkRefId"] <- "LXP102"
naptanStops[naptanStops$stop_id=="0180BAA01323", "fromID"] <- "N0148M"
naptanStops[naptanStops$stop_id=="0180BAA01323", "toID"] <- "NXP101"

naptanStops[naptanStops$stop_id=="0180BAA01324", "linkRefId"] <- "LXP102"
naptanStops[naptanStops$stop_id=="0180BAA01324", "fromID"] <- "N0148M"
naptanStops[naptanStops$stop_id=="0180BAA01324", "toID"] <- "NXP101"

naptanStops[naptanStops$stop_id=="0180BAA01325", "linkRefId"] <- "LXP102"
naptanStops[naptanStops$stop_id=="0180BAA01325", "fromID"] <- "N0148M"
naptanStops[naptanStops$stop_id=="0180BAA01325", "toID"] <- "NXP101"

naptanStops[naptanStops$stop_id=="0180BAA01326", "linkRefId"] <- "LXP102"
naptanStops[naptanStops$stop_id=="0180BAA01326", "fromID"] <- "N0148M"
naptanStops[naptanStops$stop_id=="0180BAA01326", "toID"] <- "NXP101"

naptanStops[naptanStops$stop_id=="0180BAA01327", "linkRefId"] <- "LXP102"
naptanStops[naptanStops$stop_id=="0180BAA01327", "fromID"] <- "N0148M"
naptanStops[naptanStops$stop_id=="0180BAA01327", "toID"] <- "NXP101"

naptanStops[naptanStops$stop_id=="0180BAA01328", "linkRefId"] <- "LXP102"
naptanStops[naptanStops$stop_id=="0180BAA01328", "fromID"] <- "N0148M"
naptanStops[naptanStops$stop_id=="0180BAA01328", "toID"] <- "NXP101"

naptanStops[naptanStops$stop_id=="0180BAA01329", "linkRefId"] <- "LXP102"
naptanStops[naptanStops$stop_id=="0180BAA01329", "fromID"] <- "N0148M"
naptanStops[naptanStops$stop_id=="0180BAA01329", "toID"] <- "NXP101"

naptanStops[naptanStops$stop_id=="0180BAA01330", "linkRefId"] <- "LXP102"
naptanStops[naptanStops$stop_id=="0180BAA01330", "fromID"] <- "N0148M"
naptanStops[naptanStops$stop_id=="0180BAA01330", "toID"] <- "NXP101"

naptanStops[naptanStops$stop_id=="0180BAA01331", "linkRefId"] <- "LXP102"
naptanStops[naptanStops$stop_id=="0180BAA01331", "fromID"] <- "N0148M"
naptanStops[naptanStops$stop_id=="0180BAA01331", "toID"] <- "NXP101"

naptanStops[naptanStops$stop_id=="0180BAA01332", "linkRefId"] <- "LXP102"
naptanStops[naptanStops$stop_id=="0180BAA01332", "fromID"] <- "N0148M"
naptanStops[naptanStops$stop_id=="0180BAA01332", "toID"] <- "NXP101"

naptanStops[naptanStops$stop_id=="0180BAA01333", "linkRefId"] <- "LXP102"
naptanStops[naptanStops$stop_id=="0180BAA01333", "fromID"] <- "N0148M"
naptanStops[naptanStops$stop_id=="0180BAA01333", "toID"] <- "NXP101"

naptanStops[naptanStops$stop_id=="0180BAA01334", "linkRefId"] <- "LXP102"
naptanStops[naptanStops$stop_id=="0180BAA01334", "fromID"] <- "N0148M"
naptanStops[naptanStops$stop_id=="0180BAA01334", "toID"] <- "NXP101"


#### Victoria Street R7
naptanStops[naptanStops$stop_id=="0100BRA10795", "toID"] <- "N0C0N0"

naptanStops[naptanStops$stop_id=="017000035", "name"] <- "Lyde Green P_R"
naptanStops[naptanStops$stop_id=="017000036", "name"] <- "Lyde Green P_R"

naptanStops[naptanStops$stop_id=="0170SGP90847", "linkRefId"] <- "L0BK6A"
naptanStops[naptanStops$stop_id=="0170SGP90847", "fromID"] <- "N05RJ1"
naptanStops[naptanStops$stop_id=="0170SGP90847", "toID"] <- "N0GEDV"

naptanStops[naptanStops$stop_id=="0170SGP90848", "linkRefId"] <- "L0K321"
naptanStops[naptanStops$stop_id=="0170SGP90848", "fromID"] <- "N0GEDV"
naptanStops[naptanStops$stop_id=="0170SGP90848", "toID"] <- "N05RJ1"

naptanStops[naptanStops$stop_id=="0100BRZ01713", "linkRefId"] <- "LCM101"
naptanStops[naptanStops$stop_id=="0100BRZ01713", "fromID"] <- "N07ZZ2"
naptanStops[naptanStops$stop_id=="0100BRZ01713", "toID"] <- "N06TZZ"

naptanStops[naptanStops$stop_id=="0100BRZ01713", "linkRefId"] <- "LCM101"
naptanStops[naptanStops$stop_id=="0100BRZ01713", "fromID"] <- "N07ZZ2"
naptanStops[naptanStops$stop_id=="0100BRZ01713", "toID"] <- "N06TZZ"

naptanStops[naptanStops$stop_id=="010000044", "linkRefId"] <- "LCM123"
naptanStops[naptanStops$stop_id=="010000044", "fromID"] <- "NCM106"
naptanStops[naptanStops$stop_id=="010000044", "toID"] <- "NCM107"

naptanStops[naptanStops$stop_id=="010000045", "linkRefId"] <- "LCM112"
naptanStops[naptanStops$stop_id=="010000045", "fromID"] <- "NEM107"
naptanStops[naptanStops$stop_id=="010000045", "toID"] <- "NEM106"

naptanStops[naptanStops$stop_id=="0170SGB20115", "linkRefId"] <- "LEM110"
naptanStops[naptanStops$stop_id=="0170SGB20115", "fromID"] <- "N0VHX6"
naptanStops[naptanStops$stop_id=="0170SGB20115", "toID"] <- "N0PAK5"

naptanStops[naptanStops$stop_id=="0170SGB20131", "linkRefId"] <- "L0LNUQ"
naptanStops[naptanStops$stop_id=="0170SGB20131", "fromID"] <- "N0CP5V"
naptanStops[naptanStops$stop_id=="0170SGB20131", "toID"] <- "N0TWNL"

naptanStops[naptanStops$stop_id=="0170SGB20133", "linkRefId"] <- "L0TQLJ"
naptanStops[naptanStops$stop_id=="0170SGB20133", "fromID"] <- "N02R13"
naptanStops[naptanStops$stop_id=="0170SGB20133", "toID"] <- "N0D6L6"


naptanStops[naptanStops$stop_id=="0170SGB20116", "toID"] <- "NMM101"

naptanStops[naptanStops$stop_id=="0170SGP90684", "linkRefId"] <- "L2X01J"
naptanStops[naptanStops$stop_id=="0170SGP90684", "fromID"] <- "N0K22U"
naptanStops[naptanStops$stop_id=="0170SGP90684", "toID"] <- "N0HY2K"

naptanStops[naptanStops$stop_id=="0170SGP90547", "linkRefId"] <- "L0XE77"
naptanStops[naptanStops$stop_id=="0170SGP90547", "fromID"] <- "N05A9X"
naptanStops[naptanStops$stop_id=="0170SGP90547", "toID"] <- "N07RXX"

naptanStops[naptanStops$stop_id=="017000059", "linkRefId"] <- "L0PR75"
naptanStops[naptanStops$stop_id=="017000059", "fromID"] <- "N0JP20"
naptanStops[naptanStops$stop_id=="017000059", "toID"] <- "N04PKE"

naptanStops[naptanStops$stop_id=="017000062", "toID"] <- "NRM101"

naptanStops[naptanStops$stop_id=="0100BRP90271", "linkRefId"] <- "L0UC90"
naptanStops[naptanStops$stop_id=="0100BRP90271", "fromID"] <- "N0YM2Z"
naptanStops[naptanStops$stop_id=="0100BRP90271", "toID"] <- "N0YKQW"

naptanStops[naptanStops$stop_id=="0170SGP90497", "linkRefId"] <- "LTM102"
naptanStops[naptanStops$stop_id=="0170SGP90497", "fromID"] <- "NTM101"
naptanStops[naptanStops$stop_id=="0170SGP90497", "toID"] <- "NTM102"

naptanStops[naptanStops$stop_id=="0170SGP90495", "linkRefId"] <- "LTM102"
naptanStops[naptanStops$stop_id=="0170SGP90495", "fromID"] <- "NTM101"
naptanStops[naptanStops$stop_id=="0170SGP90495", "toID"] <- "NTM102"

naptanStops[naptanStops$stop_id=="017000003", "linkRefId"] <- "LTM102"
naptanStops[naptanStops$stop_id=="017000003", "fromID"] <- "NTM101"
naptanStops[naptanStops$stop_id=="017000003", "toID"] <- "NTM102"

naptanStops[naptanStops$stop_id=="017000004", "linkRefId"] <- "LTM102"
naptanStops[naptanStops$stop_id=="017000004", "fromID"] <- "NTM101"
naptanStops[naptanStops$stop_id=="017000004", "toID"] <- "NTM102"

naptanStops[naptanStops$stop_id=="0170SGP90543", "linkRefId"] <- "L0Y74B"
naptanStops[naptanStops$stop_id=="0170SGP90543", "fromID"] <- "N0D63J"
naptanStops[naptanStops$stop_id=="0170SGP90543", "toID"] <- "N0AH1E"

naptanStops[naptanStops$stop_id=="0170SGP90566", "linkRefId"] <- "L0V0W9"
naptanStops[naptanStops$stop_id=="0170SGP90566", "fromID"] <- "N00YW7"
naptanStops[naptanStops$stop_id=="0170SGP90566", "toID"] <- "N0BXG1"

naptanStops[naptanStops$stop_id=="0170SGP90702", "linkRefId"] <- "LWM109"
naptanStops[naptanStops$stop_id=="0170SGP90702", "fromID"] <- "NWM105"
naptanStops[naptanStops$stop_id=="0170SGP90702", "toID"] <- "NWM109"

naptanStops[naptanStops$stop_id=="0170SGP90703", "linkRefId"] <- "LWM109"
naptanStops[naptanStops$stop_id=="0170SGP90703", "fromID"] <- "NWM105"
naptanStops[naptanStops$stop_id=="0170SGP90703", "toID"] <- "NWM109"

naptanStops[naptanStops$stop_id=="0170SGP90845", "linkRefId"] <- "L07VN4"
naptanStops[naptanStops$stop_id=="0170SGP90845", "fromID"] <- "N037FN"
naptanStops[naptanStops$stop_id=="0170SGP90845", "toID"] <- "N0E4NF"

naptanStops[naptanStops$stop_id=="010000007", "linkRefId"] <- "LWM1E1"
naptanStops[naptanStops$stop_id=="010000007", "fromID"] <- "NWM1S3"
naptanStops[naptanStops$stop_id=="010000007", "toID"] <- "NWM1S4"

naptanStops[naptanStops$stop_id=="010000033", "linkRefId"] <- "LWM1E1"
naptanStops[naptanStops$stop_id=="010000033", "fromID"] <- "NWM1S3"
naptanStops[naptanStops$stop_id=="010000033", "toID"] <- "NWM1S4"

naptanStops[naptanStops$stop_id=="010000034", "linkRefId"] <- "LWM1E1"
naptanStops[naptanStops$stop_id=="010000034", "fromID"] <- "NWM1S3"
naptanStops[naptanStops$stop_id=="010000034", "toID"] <- "NWM1S4"

naptanStops[naptanStops$stop_id=="010000035", "linkRefId"] <- "LWM1E1"
naptanStops[naptanStops$stop_id=="010000035", "fromID"] <- "NWM1S3"
naptanStops[naptanStops$stop_id=="010000035", "toID"] <- "NWM1S4"

naptanStops[naptanStops$stop_id=="0170SGP90775", "toID"] <- "NWM151"

naptanStops[naptanStops$stop_id=="0100BRP90228", "linkRefId"] <- "L0TZZP"
naptanStops[naptanStops$stop_id=="0100BRP90228", "fromID"] <- "N0AYJE"
naptanStops[naptanStops$stop_id=="0100BRP90228", "toID"] <- "N0KUGM"

toc()
saveRDS(naptanStops, "naptan/naptanStops20231011.Rds")
rm(i, testE, testNE, testN, testNW, testW, testSW, testS, testSE)
rm(naptan, naptanNA, nearestLink, newStop, rightDir_links)


# naptanStops <- readRDS("naptan/naptanStops.Rds")



