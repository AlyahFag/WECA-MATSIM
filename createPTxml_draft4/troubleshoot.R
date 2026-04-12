compareLinks <- left_join(pathLinks, network_links, by = c("linkRefId" = "ID"))

compareLinks <- left_join(pathLinks, network_links, by = "ID")

compareNodes <- left_join(pathLinks, network_nodes, by = c("Nto" = "name"))

## sometimes the pathoflinks script selects the wrong path (i.e. bus route).
## once this has been identified (*** how to identify ****),
## this link should be added to the noBusLinks.R list and the create network script
## should be run again.
## Identifying all of these links for every bus route across WofE will be really 
## time consuming, so need to find a better way of doing this.
## One option could be to edit the network file to remove the majority of links/nodes
## where buses do not travel. This would decrease the likelihood of the pathoflinks script
## selecting an erroneous route for the bus service.

## UPDATE - set bus == no in links df for links that don't have buses.
