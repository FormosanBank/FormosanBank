import os
import csv
import xml.etree.ElementTree as ET
import argparse
import re

from epark_dialects import DIALECTS_CSV, glottocodes

def main(dialects_csv, final_xml_dir):
    # Step 1: file stem -> glottocode, from the repository's dialects.csv
    dialects_dict = glottocodes(dialects_csv)

    # Step 2: Iterate through all .xml files in Final_XML and its subdirectories
    for root, dirs, files in os.walk(final_xml_dir):
        for file in files:
            if file.endswith('.xml'):
                file_path = os.path.join(root, file)
                filename_without_ext = os.path.splitext(file)[0]

                # Step 3: Check if the filename is in the dialects_dict
                if filename_without_ext in dialects_dict:
                    glottocode = dialects_dict[filename_without_ext]

                    # Step 4: Parse the XML file
                    tree = ET.parse(file_path)
                    root_element = tree.getroot()

                    # Step 5: Add the glottocode attribute
                    root_element.set('glottocode', glottocode)

                    # Step 6: Check for underscore and add the dialect attribute
                    if '_' in filename_without_ext:
                        dialect = filename_without_ext.split('_')[0]
                        root_element.set('dialect', dialect)
                    else:
                        # Single-dialect languages (e.g. Tsou, Thao, Yami,
                        # Kavalan, Kanakanavu, Saaroa, Saisiyat, Sakizaya, Truku)
                        # are stored in a file named after the language itself.
                        # The valid @dialect value for these is the language name
                        # (see QC/validation/_dialect_inventory.py); otherwise the
                        # attribute is missing and validate_xml.py V036 fires.
                        root_element.set('dialect', filename_without_ext)

                    # Step 7: Save the modified XML file
                    tree.write(file_path, encoding='utf-8', xml_declaration=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Process XML files and add glottocode and dialect attributes.')
    parser.add_argument('--dialects_csv', default=str(DIALECTS_CSV),
                        help="Path to FormosanBank's dialects.csv (default: the one at the repository root)")
    parser.add_argument('--final_xml_dir', help='Path to the Final_XML directory')
    args = parser.parse_args()
    if not args.final_xml_dir:
        parser.error("--final_xml_dir is required.")
    if not os.path.exists(args.final_xml_dir):
        parser.error(f"the path provided for --final_xml_dir, {args.final_xml_dir} doesn't exisit.")
    if not os.path.exists(args.dialects_csv):
        parser.error(f"the path provided for --dialects_csv, {args.dialects_csv} doesn't exisit.")

    main(args.dialects_csv, args.final_xml_dir)