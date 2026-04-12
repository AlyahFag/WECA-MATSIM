
## script to create a path of links for each bus route
## needs network file df
## needs stop times df

# created path with link/node indexes
# need to convert indexes to node/link ref id
# find a way to join multiple paths - between stops.
# also need to find way of calculating path from first node before bus stop, to last node after bus stop,
# this will ensure path contains the link where the bus stop is situated.

######### function: list links for route #########
### formatGTFS? : create a paths DF instead of function

# get network objects including links and nodes DFs
source('~/matsim/pt/rScript/makeNetwork.R')

# get GTFS data
source('~/matsim/pt/rScript/formatGTFS.R')

pathLinks <- oneStopTimes %>% left_join(network_links, by=c("linkRefId" = "ID")) %>% # make sure unjittered links are joined
  select(linkRefId,service_id2,stop_sequence,Nfrom,Nto) %>% 
  get_dupes() %>% mutate(service_id3 = paste0(service_id2,"_",dupe_count)) %>% 
  unique() %>% arrange(service_id3,stop_sequence)%>% group_by(service_id3) %>%  
  select(linkRefId,service_id3,stop_sequence,Nfrom,Nto)

# above pipe uses janitor::get_dupes to ensure one set of stop sequences per service_id3
# might need to do this earlier in process??


pathLinks <- pathLinks %>% mutate(pathStart = lag(Nto)) %>% 
  mutate( pathStart = ifelse(is.na(pathStart),Nfrom,pathStart) ) %>% 
  mutate( pathEnd = Nto)  # this finds the nodes corresponding to the links with bus stops

# function: take row of pathLink df, use pathStart and pathEnd as arguments...
# ... to the sfnetworks::st_network_paths function
# ... add one column of output (list of link indexes) onto pathLink df row.
# ... rbind all rows together?


#myPath <- vector()
#pathLink1row <- sample_n(pathLinks, 1)
#myPath2 <- st_network_paths(network,from = pathLink1row$pathStart, to = pathLink1row$pathEnd)
#myPath2 <- myPath2$edge_paths[[1]]
#myPath <- c(myPath, myPath2)

#myPathLinks <- links[myPath,] #use vector to index rows from links df (i.e. filter links df)

#function of above

#getPath <- function(pathLinks){
  
  #myPath <- vector()
  
  #myPath2 <- st_network_paths(network,from = pathLinks$pathStart, to = pathLinks$pathEnd)
  #myPath2 <- myPath2$edge_paths[[1]]
  #myPath2
  #myPath <- links[myPath,]
  
#}

pathLinks1 <- pathLinks %>% filter(service_id3 == "6515_7_264StapleHill_2" | service_id3 == "3860_1_266BroomHill_49")
#pathLinks1 <- pathLinks1 %>% mutate(path = getPath(pathLinks1))

#pathLinks1 <- pathLinks1 %>% mutate(path = c(0))
myPath <- tibble()
for(i in 1:nrow(pathLinks1)){
  myPath2 <- st_network_paths(network,from = pathLinks1$pathStart[i], to = pathLinks1$pathEnd[i])
  #myPath2 <- myPath2$edge_paths
  myPath <- rbind(myPath,myPath2)
  #pathLinks1[i,] <- pathLinks1[i,] %>% mutate(path = myPath2)
}

pathLinks2 <- cbind(pathLinks1,myPath)
pathLinks2 <- pathLinks2 %>% filter(service_id3 == "3860_1_266BroomHill_49")
pathLinks2 <- unlist(pathLinks2$edge_paths)

pathLinks2 <- network_links[pathLinks2,]

st_write(pathLinks2, "shp/test/pathLinks2.shp")


#pathLinks <- pathLinks %>% mutate(path = st_network_paths(network,pathStart,pathEnd))
#pathList <- setNames(split(pathLinks, seq(nrow(pathLinks))), rownames(pathLinks))

########## TEST vignette from sfnetworks ################
p1 = st_point(c(7, 51))
p2 = st_point(c(7, 52))
p3 = st_point(c(8, 52))
p4 = st_point(c(8, 51.5))

l1 = st_sfc(st_linestring(c(p1, p2)))
l2 = st_sfc(st_linestring(c(p1, p4, p3)))
l3 = st_sfc(st_linestring(c(p3, p2)))

edges = st_as_sf(c(l1, l2, l3), crs = 4326)
nodes = st_as_sf(c(st_sfc(p1), st_sfc(p2), st_sfc(p3)), crs = 4326)
edges <- edges %>% rename(geometry = x) #because geometry column has been called x for some reason?
nodes <- nodes %>% rename(geometry = x) #possibly need to reload sf package to fix (then delete these lines)

nodes$name = c("city", "village", "farm")
edges$from = c("city", "city", "farm")
edges$to = c("village", "farm", "village")

net = sfnetwork(nodes, edges, node_key = "name")
#> Checking if spatial network structure is valid...
#> Spatial network structure is valid
net_nodes <- net %>% activate("nodes") %>% st_as_sf()
path <- st_network_paths(net, from = "city", to = "farm")

net
plot(net)