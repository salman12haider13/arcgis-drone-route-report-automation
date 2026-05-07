#Developed by: Salman Haider
#Contact: salman12haider13@gmail.com 

#Load important libraries
import arcpy
import googlemaps
import polyline
from datetime import datetime,timedelta
import pandas as pd
from dateutil.parser import parse
import os

class Toolbox(object):
    def __init__(self):
        self.label = "Routes Report Automation"
        self.alias = "Routes_Report_Automation"
        # List of tool classes associated with this toolbox
        self.tools = [ListRouteAutomate]
        
class ListRouteAutomate(object):
    def __init__(self):
        self.label = "List Route Automate"
        self.description = "This tools creates the route for single orgin/destination and generates its report"
        self.canRunInBackground = False
        
    def getParameterInfo(self):
        workspace = arcpy.Parameter(
            displayName="Input Workspace",
            name="in_workspace",
            datatype="DEWorkspace",
            parameterType="Required",
            direction="Input")
            
        workspace.defaultEnvironmentName = "workspace"
        
        Excel = arcpy.Parameter(
            displayName="Input Excel File",
            name="excel_path",
            datatype="DEFile",
            parameterType="Required",
            direction="Input")
        Excel.filter.list = ['xls', 'xlsx']
            
        Sheet = arcpy.Parameter(
            displayName="Input Excel Sheet Name",
            name="sheet_name",
            datatype="GPString",
            parameterType="Required",
            direction="Input")   
        Sheet.filter.type = 'ValueList'
        
        dist = arcpy.Parameter(
            displayName="Maximum Distance Drone Can Cover (miles)",
            name="drone_distance",
            datatype="GPLong",
            parameterType="Required",
            direction="Input")
        
        payload = arcpy.Parameter(
            displayName="Maximum Payload",
            name="drone_payload",
            datatype="GPLong",
            parameterType="Required",
            direction="Input")
            
        API_key = arcpy.Parameter(
            displayName="Google API Key",
            name="api_key",
            datatype="GPString",
            parameterType="Required",
            direction="Input")
            
        parameters = [workspace, Excel, Sheet, dist, payload, API_key]

        return parameters
    
    #This fuction reads the sheets in the input excel file and populates the valuelist with sheet names
    def updateSheetName(self, Excel, Sheet):
        sheet_names_list = pd.ExcelFile(Excel.valueAsText)
        Sheet.filter.list = sheet_names_list.sheet_names
    
    #This function updates the sheet names if input excel is changed
    def updateParameters(self, parameters):
        if parameters[1].altered:
            self.updateSheetName(parameters[1],parameters[2])
    
    #Since the google directions api does not provide route for departure times
    #in the past and only generates directions for future departure times, we have
    #used this function to check what was the day at the time of departure in the
    #past and then calculate the date for that day in near future and send api
    #request based on that date
    def getDate(self, Date, Time):
        old_date = parse(Date)
        old_day = old_date.strftime('%A')
        cur_date = datetime.now()
        print(old_date)
        print(old_day)
        print(cur_date)
        for i in range(7):
            cur_date = cur_date + timedelta(days = 1)
            if old_day == cur_date.strftime('%A'):
                break
        new_date = cur_date.strftime('%Y-%m-%d')
        new_date_time = new_date + ', ' + Time
        
        return parse(new_date_time)
    
    #This fuction geocodes the origin and destination addresses for making drone path
    def geocode_address(self, address, API_key):
        gmaps = googlemaps.Client(key = API_key)
        geocode_result = gmaps.geocode(address)
        latitude = geocode_result[0]['geometry']['location']['lat']
        longitude = geocode_result[0]['geometry']['location']['lng']
        #convert lat and lng to arcpy point geometery
        coords = arcpy.Point(longitude,latitude)
        return coords
        
    def create_flight_path(self, workspace, Name, origin_coords, destination_coords, Payload, payload, Dist, aprxMap):
        spatial_reference = arcpy.SpatialReference(4326)
        F_name = Name + "_Flight_path"
        arcpy.CreateFeatureclass_management(workspace, F_name, "POLYLINE", "", "DISABLED", "DISABLED", spatial_reference)
        arcpy.management.AddFields(F_name, [["Route_name", "TEXT", "", "255"],["Dist", "DOUBLE", ""],["Time_mm", "DOUBLE", ""],["Speed", "DOUBLE", ""],["Payload", "DOUBLE", ""],["Possible", "TEXT", "", "1"]])
        array = arcpy.Array([origin_coords,destination_coords])
        path = arcpy.Polyline(array, spatial_reference)
        cursor = arcpy.da.InsertCursor(F_name, ['SHAPE@'])
        cursor.insertRow([path])
        del cursor
        arcpy.CalculateGeometryAttributes_management(F_name, [["Dist", "LENGTH_GEODESIC"]], "MILES_US")
        with arcpy.da.UpdateCursor(F_name, ["Route_name","Dist","Time_mm","Speed","Payload","Possible"]) as cursor:
            for row in cursor:
                row[0] = Name
                row[1] = round(row[1],1)
                Fl_dist = row[1]
                if (Fl_dist > 0) and (Fl_dist < 51):
                   speed = 95
                elif (Fl_dist > 50) and (Fl_dist < 151):
                   speed = 105
                elif (Fl_dist > 150):
                   speed = 209
                #Distance in miles and speed in miles per hour. we multiplies it by 60 to get time in minutes
                time_mm = (row[1] / int(speed)) * 60
                row[2] = round(time_mm)
                Fl_time = row[2]
                row[3] = speed
                row[4] = int(payload)
                if (int(payload) > int(Payload)) or (Fl_dist > int(Dist)):
                    row[5] = "F"
                else:
                    row[5] = "T"
                Fl_possible = row[5]
                cursor.updateRow(row)
        aprxMap.addDataFromPath(os.path.join(workspace,F_name))
        return Fl_dist, Fl_time, Fl_possible, speed
    
    def create_drive_path(self, workspace, Name, origin, destination, API_key, Date, aprxMap):
        gmaps = googlemaps.Client(key = API_key)
        now = Date
        directions_result = gmaps.directions(origin, destination, mode="driving", departure_time=now , traffic_model="")
        spatial_reference = arcpy.SpatialReference(4326)
        F_name = Name + "_Drive_path"
        arcpy.CreateFeatureclass_management(workspace, F_name, "POLYLINE", "", "DISABLED", "DISABLED", spatial_reference)
        arcpy.management.AddFields(F_name, [["Route_name", "TEXT", "", "255"],["Dist", "DOUBLE", ""],["Time_mm", "DOUBLE", ""]])
        point = arcpy.Point()
        array = arcpy.Array()
        #getting polyline overview instead of each line to save computation time
        line = polyline.decode(directions_result[0]['overview_polyline']["points"])
        for x in line:
            point.X = x[1]
            point.Y = x[0]
            array.add(point)
        cursor = arcpy.da.InsertCursor(F_name, ['SHAPE@'])
        cursor.insertRow([arcpy.Polyline(array, spatial_reference)])
        distance = directions_result[0]['legs'][0]['distance']['value']
        #converting meters to miles
        distance = round(distance/1609.34,1)
        time_mm = directions_result[0]['legs'][0]['duration_in_traffic']['value']
        #converting time from seconds to minutes
        time_mm = round(time_mm/60)
        with arcpy.da.UpdateCursor(F_name, ["Route_name","Dist","Time_mm"]) as cursor:
            for row in cursor:
                row[0] = Name
                row[1] = distance
                Dr_dist = row[1]
                row[2] = time_mm
                Dr_time = row[2]
           
                cursor.updateRow(row)
        
        del point,array,directions_result,cursor
        aprxMap.addDataFromPath(os.path.join(workspace,F_name))
        return Dr_dist,Dr_time
    
    #This function changes the symbology of features based on attribute
    def Path_Symbology(self, aprxMap):
        lyr = aprxMap.listLayers()
        for l in lyr:
            if "Flight" in l.name:
                with arcpy.da.SearchCursor(l.name, ["Possible"]) as cursor:
                    for row in cursor:
                        possible = row[0]
        
                    if possible == "F":
                        sym = l.symbology
                        sym.renderer.symbol.applySymbolFromGallery("Ramp")
                        sym.renderer.symbol.color = {'RGB' : [255, 0, 0, 100]}
                        l.symbology = sym
                    
                    if possible == "T":
                        sym = l.symbology
                        sym.renderer.symbol.applySymbolFromGallery("Ramp")
                        sym.renderer.symbol.color = {'RGB' : [109, 222, 22, 100]}
                        l.symbology = sym
                        
            if "Drive" in l.name:
                sym = l.symbology
                sym.renderer.symbol.applySymbolFromGallery("Ramp")
                sym.renderer.symbol.color = {'RGB' : [8, 0, 255, 100]}
                l.symbology = sym
                    
    def execute(self, parameters, messages):
        workspace = parameters[0].valueAsText
        Excel = parameters[1].valueAsText
        Sheet = parameters[2].valueAsText
        Dist = parameters[3].valueAsText
        Payload = parameters[4].valueAsText
        API_key = parameters[5].valueAsText
        FIELDS = ["Branch__Route_Name_" , "Origin" , "Destination" , "Departure_Date" , "Departure_Time" , "Payload"]

        arcpy.env.workspace = workspace
        proj = arcpy.mp.ArcGISProject("CURRENT")
        aprxMap = proj.listMaps()[0]
        
        
        arcpy.ExcelToTable_conversion(Excel, "Excel_to_Table", Sheet)
        arcpy.CreateTable_management(workspace, "Report")
        arcpy.management.AddFields("Report", [["Route", "TEXT", "", "255"],["Origin", "TEXT", "", "255"],["Destination", "TEXT", "", "255"],["Dep_Date", "TEXT", "", "255"],["Dep_Time", "TEXT", "", "255"],["Flight_Dist", "DOUBLE", ""],["Drive_Dist", "DOUBLE", ""],["Flight_Time", "DOUBLE", ""],["Drive_Time", "DOUBLE", ""],["Flight_Speed", "DOUBLE", ""],["Time_Saved", "DOUBLE", ""],["GHG_Saved", "DOUBLE", ""],["Payload", "DOUBLE", ""],["Possible", "TEXT", "", "1"]])  

        with arcpy.da.SearchCursor("Excel_to_Table", FIELDS) as se_cursor:
            for row in se_cursor:
                Route_name = row[0].strip()
                Route_name = Route_name.replace(',','').replace('-','').replace('_','').replace(' ','')
                Origin = row[1]
                Destination = row[2]
                Dep_date = row[3]
                Dep_time = row[4]
                payload = row[5]
                #Speed = row[6]
                
                Future_date = self.getDate(Dep_date, Dep_time)
                origin_coords = self.geocode_address(Origin,API_key)
                destination_coords = self.geocode_address(Destination,API_key)
                Flight_dist,Flight_time,possible,speed = self.create_flight_path(workspace, Route_name, origin_coords, destination_coords, Payload, payload, Dist, aprxMap)
                Drive_dist,Drive_time = self.create_drive_path(workspace, Route_name, Origin, Destination, API_key, Future_date, aprxMap)
                saved_time = Drive_time - Flight_time
                GHG_saved = round((378.194 * Drive_dist) / 1000,1)
                with arcpy.da.InsertCursor("Report", ['Route','Origin','Destination','Dep_Date','Dep_Time','Flight_Dist','Drive_Dist','Flight_Time','Drive_Time','Flight_Speed','Time_Saved','GHG_Saved','Payload','Possible']) as in_cursor:
                    in_cursor.insertRow([Route_name,Origin,Destination,Dep_date,Dep_time,Flight_dist,Drive_dist,Flight_time,Drive_time,speed,saved_time,GHG_saved,payload,possible])
                del in_cursor
                
        del se_cursor
        self.Path_Symbology(aprxMap)
