# How to Create a Python Toolbox (`.pyt`) in ArcGIS Pro

This project was created as an ArcGIS Pro Python toolbox. A Python toolbox uses a `.pyt` file instead of a normal `.py` script.

## What is a `.pyt` File?

A `.pyt` file is a Python toolbox file used by ArcGIS Pro. It allows a Python script to behave like a normal ArcGIS geoprocessing tool with user input parameters, validation, and an execute function.

In this project, the `.pyt` file was used to create a route automation tool that accepts an input workspace, Excel route file, drone limits, and a Google API key.

## Basic Python Toolbox Structure

A Python toolbox usually has two main classes:

```python
class Toolbox(object):
    def __init__(self):
        self.label = "Toolbox Name"
        self.alias = "Toolbox_Alias"
        self.tools = [ToolClassName]
```

The `Toolbox` class defines the toolbox name and lists the tools inside the toolbox.

The second class defines the actual tool:

```python
class ToolClassName(object):
    def __init__(self):
        self.label = "Tool Name"
        self.description = "Tool description"
        self.canRunInBackground = False
```

## Main Methods Used in a `.pyt` Tool

A Python toolbox tool commonly uses these methods:

| Method | Purpose |
|---|---|
| `getParameterInfo()` | Defines the tool parameters shown in ArcGIS Pro |
| `updateParameters()` | Updates parameters dynamically before the tool runs |
| `execute()` | Runs the main processing workflow |

## Step 1: Create the `.pyt` File

In the project folder, create a file with the `.pyt` extension.

For this project, the file is:

```text
Routes_Report_Automation.pyt
```

It is stored in the `toolbox` folder.

## Step 2: Add the Toolbox Class

The toolbox class gives the toolbox a label, alias, and list of tools.

Example:

```python
class Toolbox(object):
    def __init__(self):
        self.label = "Routes Report Automation"
        self.alias = "Routes_Report_Automation"
        self.tools = [ListRouteAutomate]
```

## Step 3: Add the Tool Class

The tool class contains the actual geoprocessing tool.

Example:

```python
class ListRouteAutomate(object):
    def __init__(self):
        self.label = "List Route Automate"
        self.description = "This tool creates the route for single origin/destination and generates its report"
        self.canRunInBackground = False
```

## Step 4: Define Tool Parameters

Parameters are defined in the `getParameterInfo()` method.

In this project, the parameters include:

- Input workspace
- Input Excel file
- Excel sheet name
- Maximum drone distance
- Maximum payload
- Google API key

Example parameter:

```python
workspace = arcpy.Parameter(
    displayName="Input Workspace",
    name="in_workspace",
    datatype="DEWorkspace",
    parameterType="Required",
    direction="Input")
```

## Step 5: Add Dynamic Excel Sheet Selection

This project uses `updateParameters()` to update the sheet name list after the user selects an Excel file.

The script reads the Excel file using pandas and then adds sheet names into the parameter value list.

Example:

```python
def updateSheetName(self, Excel, Sheet):
    sheet_names_list = pd.ExcelFile(Excel.valueAsText)
    Sheet.filter.list = sheet_names_list.sheet_names
```

This makes the ArcGIS Pro tool easier to use because the user can select the sheet name instead of typing it manually.

## Step 6: Add Main Processing Code in `execute()`

The main workflow is written inside the `execute()` method.

In this project, the execute method:

1. Reads user inputs
2. Converts Excel data into an ArcGIS table
3. Creates a report table
4. Loops through route records
5. Geocodes origin and destination addresses
6. Creates drone flight paths
7. Creates driving paths
8. Calculates distance and time values
9. Inserts results into the report table
10. Applies route symbology

## Step 7: Add the Toolbox in ArcGIS Pro

To use the `.pyt` file in ArcGIS Pro:

1. Open ArcGIS Pro.
2. Open the Catalog pane.
3. Browse to the folder containing the `.pyt` file.
4. Right-click the `.pyt` file.
5. Click Add To Project.
6. Open the toolbox.
7. Run the tool.

## Step 8: Test the Tool

After creating the toolbox, test it with a small Excel file first.

Check that:

- The Excel sheet names load correctly
- The workspace is valid
- The API key is working
- Route feature classes are created
- The report table is created
- Layers are added to the map
- Symbology is applied correctly
