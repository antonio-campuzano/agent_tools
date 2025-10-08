from business_rule_editor_PoC.models.BackendResponse import BackendResponse

class AttributeServiceV2:
    def get_attributes(self):
        return [
            {"Name": "Item Title", "CleanedName": "ITEMTITLE", "Description": "Inventory Details", "FieldSources": 0},
            {"Name": "SKU", "CleanedName": "ITEMSKU", "Description": "Inventory Details", "FieldSources": 0},
            {"Name": "Maximum Price", "CleanedName": "ITEMMAXPRICE", "Description": "Pricing Info", "FieldSources": 0},
            {"Name": "Auction Description", "CleanedName": "ITEMDESCRIPTION", "Description": "Store Info", "FieldSources": 0},
            {"Name": "Reserve Price", "CleanedName": "ITEMRESERVEPRICE", "Description": "Pricing Info", "FieldSources": 0},
            {"Name": "Buy-It-Now Price", "CleanedName": "ITEMBINPRICE", "Description": "Pricing Info", "FieldSources": 0},
            {"Name": "Is a Parent Item", "CleanedName": "ISPARENT", "Description": "Relationship Types", "FieldSources": 0},
            {"Name": "SHOPIFYPRODUCTURL", "CleanedName": "SHOPIFYPRODUCTURL", "Description": "Other Attributes", "FieldSources": 0},
            {"Name": "SHOPIFYPRODUCTID", "CleanedName": "SHOPIFYPRODUCTID", "Description": "Other Attributes", "FieldSources": 0},
            {"Name": "Relationship Name", "CleanedName": "RELATIONSHIPNAME", "Description": "Relationship Types", "FieldSources": 0},
            {"Name": "Diameter", "CleanedName": "DIAMETER", "Attributes": "Accessories, Anklets, Body Jewelry, Bracelets, Charms, Cufflinks, Default, Display, Earrings, Jewelry Sets, Necklaces Pendants, Pins Brooches, Rings, Test Classification, Tiara, Watches", "FieldSources": 8},
            {"Name": "COLOR", "CleanedName": "COLOR", "Description": "Other Attributes", "FieldSources": 0},
            {"Name": "METALTYPE", "CleanedName": "METALTYPE", "Description": "Other Attributes", "FieldSources": 0},
            {"Name": "GEMTYPE1", "CleanedName": "GEMTYPE1", "Description": "Other Attributes", "FieldSources": 0},
            {"Name": "STYLENAME1", "CleanedName": "STYLENAME1", "Description": "Other Attributes", "FieldSources": 0},
            {"Name": "Image URL 2", "CleanedName": "ITEMIMAGEURL2", "Description": "Images", "FieldSources": 0},
            {"Name": "SHOPIFYTITLE", "CleanedName": "SHOPIFYTITLE", "Description": "Other Attributes", "FieldSources": 0},
            {"Name": "Update Date", "CleanedName": "ITEMLASTUPDATEDATEGMT", "Description": "Inventory Details", "FieldSources": 0},
        ]

    def get_attributes_backend_context(self) -> str:
        """
        Returns attributes as a compact <BACKEND_CONTEXT> block that the LLM can consume directly.
        """
        attributes = self.get_attributes()
        lines = []
        for a in attributes:
            desc = a.get("Description") or a.get("Attributes") or "No description"
            desc = desc.strip().rstrip(".")
            lines.append(f"- {a['CleanedName']}: {desc}.")
        block = "\n  ".join(lines)
        return BackendResponse(
                success=True, entity="AvailableFunctions",
                message="Available functions retrieved successfully",
                data=f"<BACKEND_CONTEXT>\n  <ATTRIBUTES_SUMMARY>\n  {block}\n  </ATTRIBUTES_SUMMARY>\n</BACKEND_CONTEXT>"
            )
