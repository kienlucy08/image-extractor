import arcgis
from arcgis.gis import GIS
import os
import re
import csv
import winsound
from tqdm import tqdm

def download_structure_attachments(gis, survey_item_id, save_path, filter_field=None, filter_value=None, keep_org_item=False, store_csv_w_attachments=False):
    # Access Survey123 item
    survey_by_id = gis.content.get(survey_item_id)
    
    # Access related feature service
    rel_fs = survey_by_id.related_items('Survey2Service', 'forward')[0]
    
    # Export feature service data to Excel
    item_excel = rel_fs.export(title=survey_by_id.title, export_format='Excel')
    item_excel.download(save_path=save_path)
    
    # Delete Survey123 item if specified
    if not keep_org_item:
        item_excel.delete(force=True)
    
    # Access main layer
    main_layer = rel_fs.layers[0]  # Assuming main layer is the first layer
    
    # List to store GlobalIDs and their associated customer_site_id
    global_id_to_customer_site_id = {}
    
    # Create folder to save attachments
    feature_layer_folder = os.path.join(save_path, '{}_attachments'.format(re.sub(r'[^A-Za-z0-9]+', '', main_layer.properties.name)))
    os.mkdir(feature_layer_folder)
    
    # Create CSV file to store attachments information
    if store_csv_w_attachments:
        csv_path = os.path.join(feature_layer_folder, "{}_attachments.csv".format(main_layer.properties.name))
    else:
        csv_path = os.path.join(save_path, "{}_attachments.csv".format(main_layer.properties.name))
    csv_fields = ['Parent objectId', 'Attachment path']
    with open(csv_path, 'w', newline='') as csvfile:
        csvwriter = csv.writer(csvfile)
        csvwriter.writerow(csv_fields)
        
        # Query features with filter if specified
        if filter_field and filter_value:
            query = f"{filter_field} = '{filter_value}'"
            features = main_layer.query(where=query, return_ids_only=True, order_by_fields='objectid ASC')
        else:
            features = main_layer.query(where="1=1", return_ids_only=True, order_by_fields='objectid ASC')
        
        # Initialize tqdm progress bar
        pbar = tqdm(features['objectIds'], desc=f"Layer: {main_layer.properties.name}", unit="feature")
        
        # Create a dictionary to store customer_site_id folders for each layer
        customer_folders = {}
        
        # Loop through each feature
        for feature_id in pbar:
            current_oid_attachments = main_layer.attachments.get_list(oid=feature_id)
            
            # Retrieve feature attributes to get customer_site_id and global_id
            feature = main_layer.query(object_ids=str(feature_id), return_geometry=False, out_fields='customer_site_id, globalid')
            customer_site_id = feature.features[0].attributes['customer_site_id']
            global_id = feature.features[0].attributes['globalid']
            global_id_to_customer_site_id[global_id] = customer_site_id
            
            # Create folder for the customer_site_id if it doesn't exist
            if customer_site_id not in customer_folders:
                customer_folder = os.path.join(feature_layer_folder, str(customer_site_id))
                os.mkdir(customer_folder)
                customer_folders[customer_site_id] = customer_folder
            else:
                customer_folder = customer_folders[customer_site_id]
            
            # Download attachments
            if current_oid_attachments:
                for attachment_info in current_oid_attachments:
                    attachment_id = attachment_info['id']
                    attachment_path = main_layer.attachments.download(oid=feature_id, attachment_id=attachment_id, save_path=customer_folder)
                    
                    # Optionally, write attachment information to CSV
                    if store_csv_w_attachments:
                        csvwriter.writerow([feature_id, os.path.join(customer_site_id, os.path.split(attachment_path[0])[1])])
                    
            # Update progress bar description
            pbar.set_description(f"Layer: {main_layer.properties.name} | Customer Site ID: {customer_site_id}")

    # Return the list of GlobalIDs and their associated customer_site_id
    return global_id_to_customer_site_id

def download_nested_attachments(gis, layers_to_parse, global_id_to_customer_site_id, save_path):
    # Access related feature service
    rel_fs = gis.content.get(survey_item_id).related_items('Survey2Service', 'forward')[0]
    
    # Access layers and tables
    layers = rel_fs.layers + rel_fs.tables
    
    # Iterate over layers to parse
    for layer_name in layers_to_parse:
        # Find the layer by name
        layer_to_parse = next((l for l in layers if l.properties.name == layer_name), None)
        if layer_to_parse:
            # Create folder to save attachments
            feature_layer_folder = os.path.join(save_path, '{}_attachments'.format(re.sub(r'[^A-Za-z0-9]+', '', layer_name)))
            os.mkdir(feature_layer_folder)
            
            # Create CSV file to store attachments information
            csv_path = os.path.join(feature_layer_folder, "{}_attachments.csv".format(layer_name))
            csv_fields = ['Parent objectId', 'Attachment path']
            with open(csv_path, 'w', newline='') as csvfile:
                csvwriter = csv.writer(csvfile)
                csvwriter.writerow(csv_fields)
                
                # Loop through global_ids and download attachments where ParentGlobalID matches GlobalID
                for gid, site_id in global_id_to_customer_site_id.items():
                    attachments = layer_to_parse.attachments.get_list(oid=gid)
                    if attachments:
                        for attachment_info in attachments:
                            attachment_id = attachment_info['id']
                            attachment_path = layer_to_parse.attachments.download(oid=gid, attachment_id=attachment_id, save_path=os.path.join(feature_layer_folder, str(site_id)))
                            
                            # Optionally, write attachment information to CSV
                            csvwriter.writerow([gid, os.path.join(site_id, os.path.split(attachment_path[0])[1])])

# Enter your ArcGIS Online username and password
username = os.getenv("USERNAME")
password = os.getenv("PASSWORD")

# Connect to your GIS
gis = GIS("pro")

# Enter Survey123 item ID
survey_item_id = "96560e31f0834abcbd9dbc8fedb1326c"

# Enter the directory where you want to save the attachments
save_path = r"C:\Users\MattEdrich\OneDrive - FieldSync Technologies Inc\Desktop\BatchExtractorLZ\May_2_2024_Run\Structure"

# Specify the field and value to filter by
filter_field = "customer_label"
filter_value = "TowerCo"

# Call the first function to download attachments from the main layer and capture GlobalIDs
global_id_to_customer_site_id = download_structure_attachments(gis, survey_item_id, save_path, filter_field, filter_value)

# List of layers to parse
layers_to_parse = ['basephotossss', 'groundingphotoss', 'radiationsources', 'guyattachments', 'lights', 'otherapps', 'tiainfos', 'catchalls']

# Call the second function to download attachments from nested layers
download_nested_attachments(gis, layers_to_parse, global_id_to_customer_site_id, save_path)

# Play audible chime to indicate completion
freq = [196, 261, 293, 349, 329, 293, 261, 329, 392, 523]  # List of frequencies
for f in freq:
    winsound.Beep(f, 500)  # Duration = 500ms