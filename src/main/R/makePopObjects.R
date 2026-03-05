# visualise the pop input xml file - see activity locations on map of network

setwd("~/matsim/analysis")

# import network XML file
library(rvest)
library(tidyverse)
library(xml2)
library(XML)
library(sf)

pathToPTxml <- as.character(Sys.glob("rScript/xml/pop/*.xml", dirmark = TRUE))
popTitle <- str_remove(pathToPTxml,"analysisInR/xml/pop/")
popTitle <- str_remove(popTitle,".xml")
popTitle <- as.character(popTitle)

popXML <- read_xml(pathToPTxml)

pop <- popXML %>% html_elements("person") #%>% xml_attr("id")
agentID <- popXML %>% html_elements("person") %>% xml_attr("id")

pop_acts <- list() # initialize an empty list
for(i in 1:xmlSize(pop)) {
  tempPop <- pop[[i]] %>% html_element("plan") %>% html_elements("act") %>% xml_attr("type")
  pop_acts[[length(pop_acts)+1]] <- tempPop
}

pop_x <- list() # initialize an empty list
for(i in 1:xmlSize(pop)) {
  tempPop <- pop[[i]] %>% html_element("plan") %>% html_elements("act") %>% xml_attr("x")
  pop_x[[length(pop_x)+1]] <- tempPop
}

pop_y <- list() # initialize an empty list
for(i in 1:xmlSize(pop)) {
  tempPop <- pop[[i]] %>% html_element("plan") %>% html_elements("act") %>% xml_attr("y")
  pop_y[[length(pop_y)+1]] <- tempPop
}

myPop <- tibble(agentID, pop_acts, pop_x, pop_y)
myPop <- unnest(myPop, cols = c(pop_acts, pop_x, pop_y))
myPop <- myPop %>% unique() %>% dplyr::rename(activity = pop_acts, X = pop_x, Y = pop_y)
myPop <- st_as_sf(myPop, coords = c("X", "Y"))

rm(pop, pop_acts, pop_x, pop_y, popXML, i, pathToPTxml, agentID, tempPop)
