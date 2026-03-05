
# get work locations from data frame of agent plans
setwd("~/matsim/dataPrep/population")

planCols <- colnames(yatePop) # all column names
planColsI <- str_which(planCols,"Act.\\d(?!\\.)") # index of cols - Act.1,Act.2 etc
planCols <- planCols[planColsI]
rm(planColsI)
planCols <- planCols[2:length(planCols)]

getWorkLocs <- function(df, actType = "work") {
  
  workLocs <- data.frame()
  for(i in planCols) {
    
    workLocTempDF <- df %>% filter(!! sym(i) == actType) %>% 
      select(agentName, x=paste0(i,".X"), y=paste0(i,".Y"))
    workLocs <- rbind(workLocs,workLocTempDF)
  }
  workLocs
}

workLocs <- getWorkLocs(yatePop)

workLocs_sf <- st_as_sf(workLocs, coords = c("x","y"), crs = 27700)


st_write(workLocs_sf, "shp/fromPlan/workLocs_yatePop.shp", overwrite=T)



