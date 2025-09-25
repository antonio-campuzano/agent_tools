import os
import subprocess
from agents.PoC_BreAgent.bre_agent_prompt import BRE_AGENT_PROMPT
from models.AgentBase import AgentBase
from models.Action import Action
from models.BackendResponse import BackendResponse
from colorama import Fore, Style
import random
import datetime
import datetime
import tzlocal

class BreAgent(AgentBase):
    """
    Business Rules Editor agent that helps user to build up business rules.
    """
    def __init__(self):
        self.working_directory: str | None = None

    @property
    def system_prompt(self) -> str:
        return BRE_AGENT_PROMPT

    def stream_output(self, action, output_type, data):
        """
        Print real-time output for an action with a clear prefix and color.
        output_type: 'stdout', 'stderr', 'web', etc.
        data: the output chunk/line
        """
        print(f"[AGENT OUTPUT] ({output_type}){data}")

    CURRENT_EXPRESSION = ""
    # ---------------------------------------------------------------------
    # Public – main entry point used by the orchestrator
    # ---------------------------------------------------------------------
    def execute_action(self, action: Action, output_callback=None) -> BackendResponse: 
        """Actions execution"""
        action_name = action.name
        parameters = action.parameters

        def get_param(name: str, default: str = "Unknown") -> str:
            param = next((p for p in parameters if p.field == name), None)
            return param.value if param else default    

        if action_name == "get_functions":
            filters = get_param("filters", None)
            return self.get_functions(filters)
        elif action_name == "get_attributes":
            return self.get_attributes()
        elif action_name == "get_current_expression":
            return self.get_current_expression()
        elif action_name == "set_current_expression":
            new_expression = get_param("new_expression", "")
            return self.set_current_expression(new_expression)
        elif action_name == "propose_expression_to_user":
            plain_english = get_param("plain_english", "")
            bre_expression = get_param("bre_expression", "")
            return self.propose_expression_to_user(plain_english, bre_expression)


    def wait_confirmation_actions(self, action: Action, backend_response: BackendResponse) -> BackendResponse:
        action_name = action.name
        parameters = action.parameters

        def get_param(name: str, default: str = "Unknown") -> str:
            param = next((p for p in parameters if p.field == name), None)
            return param.value if param else default    
        
        if action_name == "propose_expression_to_user":
            plain_english = get_param("plain_english", "")
            bre_expression = get_param("bre_expression", "")
            return self.propose_expression_to_user(plain_english, bre_expression)
    
    def propose_expression_to_user(self, plain_english: str, bre_expression: str):
        message = f"Proposed BRE Expression:\n{bre_expression}\n\nPlain English Explanation:\n{plain_english}"
        return BackendResponse(
            success=True,
            entity="ProposedExpression",
            message=message,
            data={
                "plain_english": plain_english,
                "bre_expression": bre_expression
            }
        )
    def get_current_expression(self):
        return BackendResponse(
            success=True,
            entity="CurrentExpression",
            message="Current BRE expression retrieved successfully.",
            data={self.CURRENT_EXPRESSION}
        )
    def set_current_expression(self, new_expression: str):
        self.CURRENT_EXPRESSION = new_expression
        return BackendResponse(
            success=True,
            entity="CurrentExpression",
            message="Current BRE expression set successfully.",
            data={self.CURRENT_EXPRESSION}
        )
    def get_attributes(self):
        data = [
            {
                "Name": "Item Title",
                "CleanedName": "ITEMTITLE",
                "Description": "Inventory Details",
                "FieldSources": 0
            },
            {
                "Name": "SKU",
                "CleanedName": "ITEMSKU",
                "Description": "Inventory Details",
                "FieldSources": 0
            },
            {
                "Name": "Maximum Price",
                "CleanedName": "ITEMMAXPRICE",
                "Description": "Pricing Info",
                "FieldSources": 0
            },
            {
                "Name": "Auction Description",
                "CleanedName": "ITEMDESCRIPTION",
                "Description": "Store Info",
                "FieldSources": 0
            }, 
            {
                "Name": "Reserve Price",
                "CleanedName": "ITEMRESERVEPRICE",
                "Description": "Pricing Info",
                "FieldSources": 0
            },
            {
                "Name": "Buy-It-Now Price",
                "CleanedName": "ITEMBINPRICE",
                "Description": "Pricing Info",
                "FieldSources": 0
            },
            {
                "Name": "Is a Parent Item",
                "CleanedName": "ISPARENT",
                "Description": "Relationship Types",
                "FieldSources": 0
            },
            {
                "Name": "SHOPIFYPRODUCTURL",
                "CleanedName": "SHOPIFYPRODUCTURL",
                "Description": "Other Attributes",
                "FieldSources": 0
            },
            {
                "Name": "SHOPIFYPRODUCTID",
                "CleanedName": "SHOPIFYPRODUCTID",
                "Description": "Other Attributes",
                "FieldSources": 0
            },
            {
                "Name": "Relationship Name",
                "CleanedName": "RELATIONSHIPNAME",
                "Description": "Relationship Types",
                "FieldSources": 0
            },
            {
                "Name": "Diameter",
                "CleanedName": "DIAMETER",
                "Attributes": "Accessories, Anklets, Body Jewelry, Bracelets, Charms, Cufflinks, Default, Display, Earrings, Jewelry Sets, Necklaces Pendants, Pins Brooches, Rings, Test Classification, Tiara, Watches",
                "FieldSources": 8
            },
            {
                "Name": "COLOR",
                "CleanedName": "COLOR",
                "Description": "Other Attributes",
                "FieldSources": 0
            },
            {
                "Name": "METALTYPE",
                "CleanedName": "METALTYPE",
                "Description": "Other Attributes",
                "FieldSources": 0
            },
            {
                "Name": "GEMTYPE1",
                "CleanedName": "GEMTYPE1",
                "Description": "Other Attributes",
                "FieldSources": 0
            },
            {
                "Name": "STYLENAME1",
                "CleanedName": "STYLENAME1",
                "Description": "Other Attributes",
                "FieldSources": 0
            },
            {
                "Name": "Image URL 2",
                "CleanedName": "ITEMIMAGEURL2",
                "Description": "Images",
                    "FieldSources": 0
            },
            {
                "Name": "SHOPIFYTITLE",
                "CleanedName": "SHOPIFYTITLE",
                "Description": "Other Attributes",
                "FieldSources": 0
            }, 
            {
                "Name": "Update Date",
                "CleanedName": "ITEMLASTUPDATEDATEGMT",
                "Description": "Inventory Details",
                "FieldSources": 0
            }
        ]
        return BackendResponse(
            success=True,
            entity="AvailableAttributes",
            message="Available attributes retrieved successfully.",
            data=data
        )
    def get_functions(self, filters: list[str] | None = None):
        data = [
            {   
            "Name": "ADDTOCURRENTDATE",
            "GroupName": "stringFuncGroup",
            "Category": "Date",
            "Description": "Adds an amount to time to the current date.",
            "ExampleUsage": "ADDTOCURRENTDATE(\"yyyy-MM-dd\", \"d\", 30)",
            "ExampleOutput": "2007-05-25 <i>if today is April 25</i>",
            "Filters":["date","relative","format","current"]
        },
        {
            "Name": "ADDTODATE",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Adds an amount to time to the a given date and returns it in the specified format.",
            "ExampleUsage": "ADDTODATE(\"2/2/2008\", \"M/d/yyyy\", \"d\", 30)",
            "ExampleOutput": "3/3/2008",
            "Filters":["date","relative","format","parse"]
        },
        {
            "Name": "BETWEEN",
            "GroupName": "boolFuncGroup",
            "Category": "String Functions",
            "Description": "Returns a true/false value indicating whether the passed value is between the passed min and max limits",
            "ExampleUsage": "BETWEEN($retailprice, 1.00, 5.00)",
            "ExampleOutput": "True",
            "Filters":["logic","math","compare"]
        },
        {
            "Name": "CEILING",
            "GroupName": "stringFuncGroup",
            "Category": "Math Functions",
            "Description": "Returns the largest whole number greater than or equal to the input number.",
            "ExampleUsage": "CEILING(1.23)",
            "ExampleOutput": "2",
            "Filters": ["math", "round"]
        },
        {
            "Name": "CONCATENATE",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Joins up to 8  text strings into one string. NOTE: does NOT automatically put spaces between inputs. See example",
            "ExampleUsage": "CONCATENATE (\"Hello\",\" \",\"there\")",
            "ExampleOutput": "Hello there",
            "Filters":["string","join","transform"]
        },
        {
            "Name": "CONTAINS",
            "GroupName": "boolFuncGroup",
            "Category": "String Functions",
            "Description": "Whether search text occurs in a string.",
            "ExampleUsage": "CONTAINS(\"cookies\", \"ook\")",
            "ExampleOutput": "TRUE",
            "Filters":["string","logic","search"]
        },
        {
            "Name": "CONTAINSWORDLIST",
            "GroupName": "boolFuncGroup",
            "Category": "String Functions",
            "Description": "Examines each word in input text, and will return TRUE if at least one word is in the supplied list.",
            "ExampleUsage": "CONTAINSWORDLIST(\"mylist\",\"Big Box of Stuff\")",
            "ExampleOutput": "TRUE [assumes there is a list called \"mylist\" that contains the entries \"Big\" -> \"Huge\" and \"Stuff\" -> \"Things\"]",
            "Filters":["string","list","logic","lookup","search"]
        },
        {
            "Name": "DEDUP",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Given a delimited list of items and the delimiter, returns an alphabetically sorted delimited list of the unique items",
            "ExampleUsage": "DEDUP(\"Black,Black,Black,Black,Black,Brown,Brown,Navy Blue,Navy Blue\",\",\")",
            "ExampleOutput": "Black,Brown,Navy Blue",
            "Filters":["string","list","unique","sort"]
        },
        {
            "Name": "ENDSWITH",
            "GroupName": "boolFuncGroup",
            "Category": "String Functions",
            "Description": "Returns a true/false value indicating whether the passed text ends with the passed string",
            "ExampleUsage": "ENDSWITH($itemtitle, \"Hat\")",
            "ExampleOutput": "True",
            "Filters":["string","logic","search"]
        },
        {
            "Name": "EVAL",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Given some text, it treats the text as if it were a business rule, and runs it. If the text is not a valid business rule, it will cause an error on each item in the feed.",
            "ExampleUsage": "EVAL(\"$title\")",
            "ExampleOutput": "",
            "Filters":["advanced","logic"]
        },
        {
            "Name": "FLOOR",
            "GroupName": "stringFuncGroup",
            "Category": "Math Functions",
            "Description": "Returns the largest whole number less than or equal to the input number.",
            "ExampleUsage": "FLOOR(1.23)",
            "ExampleOutput": "1",
            "Filters":["math","round"]
        },
        {
            "Name": "FOREACHCHILD",
            "GroupName": "stringFuncGroup",
            "Category": "Advanced",
            "Description": "Eval a function for each child of the current item",
            "ExampleUsage": "FOREACHCHILD(IF($Quanity > 0, CONCATENATE(\"~\", $Color), \"\"))",
            "ExampleOutput": "~Red~Blue~Green [assumes three in stock child items with an attribute called COLOR, with the values Red, Blue, and Green]",
            "Filters":["advanced","children","iterate"]
        },
        {
            "Name": "FORMATCURRENCY",
            "GroupName": "stringFuncGroup",
            "Category": "Currency Functions",
            "Description": "Formats a number to a currency value.",
            "ExampleUsage": "FORMATCURRENCY(\"4\")",
            "ExampleOutput": "4",
            "Filters":["currency","format"]
        },
        {
            "Name": "FORMATNUMBER",
            "GroupName": "stringFuncGroup",
            "Category": "Math Functions",
            "Description": "Formats a number according to a format specification.  Use \"Fx\" to format to x digits after the decimal",
            "ExampleUsage": "FORMATNUMBER(2.0/3.0, \"F5\")",
            "ExampleOutput": "0.66667",
            "Filters":["math","format","precision"]
        },
        {
            "Name": "GETADWORDSGROUPING",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Returns a Google Shopping Adwords Grouping.",
            "ExampleUsage": "GETADWORDSGROUPING()",
            "ExampleOutput": "",
            "Filters":["ads"]
        },
        {
            "Name": "GETADWORDSLABELS",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Returns a comma separated list of Google Shopping Adwords Labels.",
            "ExampleUsage": "GETADWORDSLABELS()",
            "ExampleOutput": "",
            "Filters":["ads","tags-labels"]
        },
        {
            "Name": "GETATTRIBUTEVALUE",
            "GroupName": "stringFuncGroup",
            "Category": "Misc/Other",
            "Description": "Gets the value for the attribute based on attribute name.",
            "ExampleUsage": "GETATTRIBUTEVALUE(\"attribute name\")",
            "ExampleOutput": "Value for attribute name from attributes collection.",
            "Filters":["context","attribute","lookup"]
        },
        {
            "Name": "GETBID",
            "GroupName": "numFuncGroup",
            "Category": "Misc/Other",
            "Description": "Gets the current bid value for the current SKU on the current provider",
            "ExampleUsage": "GETBID($itemsku)",
            "ExampleOutput": "0 (or whatever the bid value is eg 1.00, 2.50, etc)",
            "Filters":["ads","price/bid","context"]
        },
        {
            "Name": "GETCATEGORYMAPPINGFORSITE",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Gets the site category for the specified provider that is mapped to the specified customer category.  An optional third parameter may be set to true to return the text category instead of the numeric category, if applicable.",
            "ExampleUsage": "GETCATEGORYMAPPINGFORSITE(\"ProviderName\", \"CustomerCategory\")",
            "ExampleOutput": "Site > Category",
            "Filters":["context","lookup","category"]
        },
        {
            "Name": "GETCONTEXTVALUE",
            "GroupName": "stringFuncGroup",
            "Category": "Lookup Lists",
            "Description": "Returns one of several pieces of information about a running export task, such as the name of the site.",
            "ExampleUsage": "GETCONTEXTVALUE(\"sitecode\")",
            "ExampleOutput": "Shopzilla",
            "Filters":["context","context-read"]
        },
        {
            "Name": "GETCURRENCYCODE",
            "GroupName": "stringFuncGroup",
            "Category": "Currency Functions",
            "Description": "Gets the currency code for a locale.",
            "ExampleUsage": "GETCURRENCYCODE(\"en-GB\")",
            "ExampleOutput": "GBP",
            "Filters":["currency","lookup"]
        },
        {
            "Name": "GETCURRENCYEXCHANGE",
            "GroupName": "stringFuncGroup",
            "Category": "Currency Functions",
            "Description": "Returns the latest currency conversion rate from one currency code to another.",
            "ExampleUsage": "GETCURRENCYEXCHANGE(\"USD\", \"EUR\")",
            "ExampleOutput": "0.832639",
            "Filters":["currency","fx"]
        },
        {
            "Name": "GETCURRENTDATE",
            "GroupName": "stringFuncGroup",
            "Category": "Date",
            "Description": "Gets the current date in the desired format.",
            "ExampleUsage": "GETCURRENTDATE(\"MM-dd-yyyy\")",
            "ExampleOutput": "07-23-2009",
            "Filters":["date","current","format"]
        },
        {
            "Name": "GETDAYSBETWEEN",
            "GroupName": "numFuncGroup",
            "Category": "Date",
            "Description": "Returns the number of days between the two dates specified in the rule. If both dates are the same, the result is zero.",
            "ExampleUsage": "GETDAYSBETWEEN(\"05/25/2015\", \"06/25/2015\", \"MM/dd/yyyy\")",
            "ExampleOutput": "31",
            "Filters":["date","difference","math"]
        },
        {
            "Name": "GETDAYSSINCE",
            "GroupName": "numFuncGroup",
            "Category": "Date",
            "Description": "Returns the number of days between the current date and the date specified in the rule.",
            "ExampleUsage": "GETDAYSSINCE(\"01/01/2015\",\"MM/dd/yyyy\")",
            "ExampleOutput": "If current date is 01/16/2015, this will return 15",
            "Filters":["date","difference","relative"]
        },
        {
            "Name": "GETDESCRIPTION",
            "GroupName": "stringFuncGroup",
            "Category": "Misc/Other",
            "Description": "Gets the value from description templates based on the template name.",
            "ExampleUsage": "GETDESCRIPTION(\"mydescription\")",
            "ExampleOutput": "A value for mydescription from description templates collection.",
            "Filters":["context","lookup"]
        },
        {
            "Name": "GETIMAGEPLACEMENTVALUE",
            "GroupName": "stringFuncGroup",
            "Category": "Misc/Other",
            "Description": "Gets image url based on image placement name.",
            "ExampleUsage": "GETIMAGEPLACEMENTVALUE(\"image placement name\")",
            "ExampleOutput": "Value for image placement name from image placements.",
            "Filters":["context","lookup","url-html"]
        },
        {
            "Name": "GETLABELS",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Returns a comma separated list of inventory labels that contain the current item",
            "ExampleUsage": "GETLABELS($itemsku)",
            "ExampleOutput": "",
            "Filters":["inventory","tags-labels"]
        },
        {
            "Name": "GETMAXVENDORCOST",
            "GroupName": "stringFuncGroup",
            "Category": "Math Functions",
            "Description": "Retrieves the maximum vendor cost from a list of pipe delimited distribution center codes",
            "ExampleUsage": "GETMAXVENDORCOST(\"Atlanta|Morrisville\"), GETMAXVENDORCOST(\"\")",
            "ExampleOutput": "",
            "Filters":["inventory","math","compare","vendor-cost"]
        },
        {
            "Name": "GETMINVENDORCOST",
            "GroupName": "stringFuncGroup",
            "Category": "Math Functions",
            "Description": "Retrieves the minimum vendor cost from a list of pipe delimited distribution center codes",
            "ExampleUsage": "GETMINVENDORCOST(\"Atlanta|Morrisville\"), GETMINVENDORCOST(\"\")",
            "ExampleOutput": "",
            "Filters":["inventory","math","compare","vendor-cost"]
        },
        {
            "Name": "GETPARENTVALUE",
            "GroupName": "stringFuncGroup",
            "Category": "Misc/Other",
            "Description": "Gets the parent value by attribute or field name.",
            "ExampleUsage": "GETPARENTVALUE(\"myfieldname\")",
            "ExampleOutput": "The value from the channel-specific parent.",
            "Filters":["context","parent","attribute"]
        },
        {
            "Name": "GETPART",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Gets the nth part of a text string, where the parts are separated by some character(s).  Counts backwards from the end if a negative number is passed.",
            "ExampleUsage": "GETPART(\"Clothing --> Pants --> Velvet Bellbottoms\", \"-->\", 3)",
            "ExampleOutput": "Velvet Bellbottoms",
            "Filters":["string","split","extract"]
        },
        {
            "Name": "GETPLAPROMOTIONLABELS",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Returns a comma separated list of Google Shopping Promotion Labels.",
            "ExampleUsage": "GETPLAPROMOTIONLABELS()",
            "ExampleOutput": "",
            "Filters":["ads","tags-labels"]
        },
        {
            "Name": "GETPRODUCTTAGS",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Returns a comma separated list of product tags on the current item",
            "ExampleUsage": "GETPRODUCTTAGS()",
            "ExampleOutput": "Top Seller, Recently Sold Out",
            "Filters":["inventory","tags-labels"]
        },
        {
            "Name": "GETRAWDCQTY",
            "GroupName": "dcInfoFuncGroup",
            "Category": "Number Functions",
            "Description": "Use with caution: Retrieves raw (unprocessed) DC quantity. Site context (DC enablement and priority for a site), buffers, ceilings, listing bids, and Order Routing rules are NOT accounted for in this output. Consider approaching your use-case with $topprioritydccode - a field that returns the DC most likely to fulfill the order. It is more efficient than GETRAWDCQTY and can be used for a wider variety of use-cases with simple logic.",
            "ExampleUsage": "GETRAWDCQTY(\"Morrisville\")",
            "ExampleOutput": "15",
            "Filters":["inventory","dc-quantity"]
        },
        {
            "Name": "GETSPECIALCHAR",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Inserts either a single (APOS) or double (QUOT) quote into a text string.",
            "ExampleUsage": "GETSPECIALCHAR(\"APOS\")",
            "ExampleOutput": "'",
            "Filters":["string","transform","specialchar"]
        },
        {
            "Name": "GETTRACKINGURL",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Gets the tracking URL for the current SKU",
            "ExampleUsage": "GETTRACKINGURL($itemsku)",
            "ExampleOutput": "http://url/?trackingparameters",
            "Filters":["inventory","url-html","tracking"]
        },
        {
            "Name": "HTMLDECODE",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Converts html-encoded entities to their un-encoded form",
            "ExampleUsage": "HTMLDECODE(\"&amp;amp;\")",
            "ExampleOutput": "&amp;",
            "Filters":["transform","url-html"]
        },
        {
            "Name": "IF",
            "GroupName": "stringFuncGroup",
            "Category": "Programming",
            "Description": "Returns one value if a specified true/false condition is true, and another if it is false.",
            "ExampleUsage": "IF ($shippingprice > 0, $shippingprice, 5.00)",
            "ExampleOutput": "shipping value or 5",
            "Filters":["logic"]
        },
        {
            "Name": "IFBLANK",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Takes 2 to 8 inputs, and returns the first one that is not blank.",
            "ExampleUsage": "IFBLANK($shippingprice, \"SEE SITE\")",
            "ExampleOutput": "SEE SITE if no shipping amount.",
            "Filters":["logic","null"]
        },
        {
            "Name": "IFTOOLONG",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Checks to see if text exceeds a given length.  If it does, the alternate text is returned.",
            "ExampleUsage": "IFTOOLONG(\"this is too long\",20,\"this is not\")<br/>IFTOOLONG(\"this is too long\",15,\"this is not\")",
            "ExampleOutput": "this is too long<br/>this is not",
            "Filters":["string","logic","length","truncate"]
        },
        {
            "Name": "ISBLANK",
            "GroupName": "boolFuncGroup",
            "Category": "String Functions",
            "Description": "Returns true if a passed string is blank, false otherwise.",
            "ExampleUsage": "ISBLANK(\" \")",
            "ExampleOutput": "TRUE",
            "Filters":["logic","null"]
        },
        {
            "Name": "ISINDELIMITEDLIST",
            "GroupName": "boolFuncGroup",
            "Category": "String Functions",
            "Description": "Returns a true/false value indicating whether the passed value is contained in the delimited list",
            "ExampleUsage": "ISINDELIMITEDLIST($size, \",\", \"small, medium, large\")",
            "ExampleOutput": "True",
            "Filters":["list","logic","search"]
        },
        {
            "Name": "ISINLIST",
            "GroupName": "boolFuncGroup",
            "Category": "Lookup Lists",
            "Description": "Whether a passed text value exists in the specified lookup list. Optionally, pass a third parameter, \"partial\", to allow partial matches.",
            "ExampleUsage": "ISINLIST(\"Excluded Items\", $model)<br/>ISINLIST(\"Excluded Items\",$model,\"partial\")",
            "ExampleOutput": "TRUE if inventory item is in the excluded list<br/>Example of partial match",
            "Filters":["list","logic","lookup","search"]
        },
        {
            "Name": "ISNUMERIC",
            "GroupName": "boolFuncGroup",
            "Category": "Math Functions",
            "Description": "Whether a text string can be evaluated as a numeric value.",
            "ExampleUsage": "ISNUMERIC(\"9.95\")",
            "ExampleOutput": "TRUE",
            "Filters":["math","logic","validate"]
        },
        {
            "Name": "ISZERO",
            "GroupName": "boolFuncGroup",
            "Category": "Math Functions",
            "Description": "Whether a text string can be evaluated to zero.",
            "ExampleUsage": "ISZERO(\"See site\")",
            "ExampleOutput": "FALSE",
            "Filters":["math","logic","validate"]
        },
        {
            "Name": "JOIN",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Joins up to 8 text strings into one string separated by a given value.",
            "ExampleUsage": "JOIN(\":\",\"Hello\",\"World\",\"!\")",
            "ExampleOutput": "Hello:World:!",
            "Filters":["string","join","list"]
        },
        {
            "Name": "JOINNB",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Joins up to 8 text strings into one string separated by a given value. If any of the input text strings are blank, they will be ignored and the extra delimiters will NOT be included in the output.",
            "ExampleUsage": "JOINNB(\":\",\"Hello\",\"\",\"World\",\"\",\"!\")",
            "ExampleOutput": "Hello:World:!",
            "Filters":["string","join","list","skip-blanks"]
        },
        {
            "Name": "JOINNBCHILDVALUES",
            "GroupName": "stringFuncGroup",
            "Category": "Misc/Other",
            "Description": "Joins all non-blank child values by a delimiter for a specified attribute or field name. An optional third parameter can be specified to dedupe the values, which is false by default. Sorts the output alphabetically.",
            "ExampleUsage": "JOINNBCHILDVALUES(\",\",\"color\",”true”)",
            "ExampleOutput": "Blue,Green,Red",
            "Filters":["advanced","children","join","list","dedup","sort"]
        },
        {
            "Name": "LEFT",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Returns the specified number of characters from the left of a text string.",
            "ExampleUsage": "LEFT(\"Hello world!\" , 2)",
            "ExampleOutput": "He",
            "Filters":["string","substring"]
        },
        {
            "Name": "LEFTPARTS",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Given an input text value, a maximum number of words (call it \"N\") and a delimiter, will return the first N words of the input text.",
            "ExampleUsage": "LEFTPARTS(\"The|quick|brown|fox\",3,\"|\")",
            "ExampleOutput": "The|quick|brown",
            "Filters":["string","split","list"]
        },
        {
            "Name": "LEFTWORD",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Given an input text, a maximum length, and a delimiter, will return the longest portion of the input text that is not longer than the maximum length AND is truncated at an instance of the delimiter.",
            "ExampleUsage": "LEFTWORD(\"The quick brown fox\",10,\" \")",
            "ExampleOutput": "The quick",
            "Filters":["string","substring","word-boundary"]
        },
        {
            "Name": "LENGTH",
            "GroupName": "numFuncGroup",
            "Category": "String Functions",
            "Description": "Returns the number of characters in a string.",
            "ExampleUsage": "LENGTH(\"Hello world!\")",
            "ExampleOutput": "12",
            "Filters":["string","length","measure"]
        },
        {
            "Name": "LOOKUP",
            "GroupName": "stringFuncGroup",
            "Category": "Lookup Lists",
            "Description": "Gets a value from the named lookup list based on the specified key. Optionally, pass a third parameter, \"partial\", to allow partial matches.",
            "ExampleUsage": "LOOKUP(\"mylist\", $model)<br/>LOOKUP(\"mylist\",$model,\"partial\")",
            "ExampleOutput": "A value from mylist for the given model/SKU.<br/>Example of partial match",
            "Filters":["list","lookup"]
        },
        {
            "Name": "LTRIM",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Removes all whitespace characters from the beginning of a text string.",
            "ExampleUsage": "LTRIM(\"&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;toast&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;\")",
            "ExampleOutput": "toast&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;",
            "Filters":["string","trim"]
        },
        {
            "Name": "MAX",
            "GroupName": "stringFuncGroup",
            "Category": "Math Functions",
            "Description": "Takes 2 to 8 numeric inputs, returns the largest.",
            "ExampleUsage": "MAX(3,4,1,2) or MAX(\"3,4,1,2\")",
            "ExampleOutput": "4",
            "Filters":["math","compare","aggregate"]
        },
        {
            "Name": "MIN",
            "GroupName": "stringFuncGroup",
            "Category": "Math Functions",
            "Description": "Takes 2 to 8 numeric inputs, returns the smallest.",
            "ExampleUsage": "MIN(3,4,1,2) or MIN(\"3,4,1,2\")",
            "ExampleOutput": "1",
            "Filters":["math","compare","aggregate"]
        },
        {
            "Name": "NOT",
            "GroupName": "boolFuncGroup",
            "Category": "Misc/Other",
            "Description": "Returns true if a test is false and false if a test is true.",
            "ExampleUsage": "NOT(ISNUMERIC(\"Cat\"))",
            "ExampleOutput": "TRUE",
            "Filters": ["logic"]

        },
        {
            "Name": "PROPER",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Proper-cases (aka Title Cases) the input text.",
            "ExampleUsage": "PROPER(\"This is my title.\")",
            "ExampleOutput": "This Is My Title.",
            "Filters":["transform","case"]
        },
        {
            "Name": "REDUCE",
            "GroupName": "stringFuncGroup",
            "Category": "Advanced",
            "Description": "Combines the values from a given attribute of all child items into a single value, by using a user-supplied rule.",
            "ExampleUsage": "REDUCE(FUNCTION(VARS(@X,@Y), CONCATENATE(@X,\"~\",@Y)), $CHILDREN.COLOR,\"\")",
            "ExampleOutput": "~Red~Blue~Green [assumes three child items with an attribute called COLOR, with the values Red, Blue, and Green]",
            "Filters":["advanced","aggregate","children"]
        },
        {
            "Name": "REDUCELIST",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Combines the values from a given lookup list into a single value, by using a user-supplied rule.",
            "ExampleUsage": "REDUCELIST(FUNCTION(VARS(@X,@Y,@Z), CONCATENATE(@X,\"~\",@Y)), \"some list\",\"\")",
            "ExampleOutput": "~Red~Blue~Green [assumes a list child called \"some list\", with the names Red, Blue, and Green]",
            "Filters":["advanced","aggregate","list"]
        },
        {
            "Name": "REGEXGET",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Returns the first match of a regular expression, or blank if no match. Optionally, can be given an index for match and group, for when the regular expression appears mutliple times or contains capture groups.",
            "ExampleUsage": "REGEXGET(\"Book\",\"o+\")<BR />REGEXTGET(\"&lt;img src='http://www.mysite.com/img1.jpg' /&gt; &lt;img src='http://www.mysite.com/img2.jpg'/&gt;\",\"src='(.+?)'\", 2, 2)",
            "ExampleOutput": "oo<BR />http://www.mysite.com/img2.jpg",
            "Filters":["regex","string","extract"]
        },
        {
            "Name": "REGEXMATCH",
            "GroupName": "boolFuncGroup",
            "Category": "String Functions",
            "Description": "Returns true if a string contains a regular expression, false otherwise.",
            "ExampleUsage": "REGEXMATCH(\"Book\",\"o+\")",
            "ExampleOutput": "TRUE",
            "Filters": ["regex", "match", "pattern", "boolean", "text"],
            "Filters":["regex","logic"]
        },
        {
            "Name": "REGEXREPLACE",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Finds text within a string using a regular expression and replaces all matches with new text.",
            "ExampleUsage": "REGEXREPLACE(\"     Hello\", \"^[ \t]+\", \"\")",
            "ExampleOutput": "Hello",
            "Filters":["regex","string","replace"]
        },
        {
            "Name": "REPLACE",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Finds text within a string and replaces all matches with new text.",
            "ExampleUsage": "REPLACE(\"coconut\", \"co\", \"wing\")",
            "ExampleOutput": "wingwingnut",
            "Filters":["string","replace"]
        },
        {
            "Name": "REPLACEWORDLIST",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Examines each word in input text, and will substitute its corresponding lookup value from the supplied list, if it exists.",
            "ExampleUsage": "REPLACEWORDLIST(\"mylist\",\"Big Box of Stuff\")",
            "ExampleOutput": "Huge Box of Things [assumes there is a list called \"mylist\" that contains the entries \"Big\" -> \"Huge\" and \"Stuff\" -> \"Things\"]",
            "Filters":["string","list","replace","lookup"]
        },
        {
            "Name": "RIGHT",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Returns the specified number of characters from the right of a text string.",
            "ExampleUsage": "RIGHT(\"Hello world!\" , 2)",
            "ExampleOutput": "d!",
            "Filters":["string","substring"]
        },
        {
            "Name": "RIGHTPARTS",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Given an input text value, a maximum number of words (call it \"N\") and a delimiter, will return the last N words of the input text.",
            "ExampleUsage": "RIGHTPARTS(\"The|quick|brown|fox\",3,\"|\")",
            "ExampleOutput": "quick|brown|fox",
            "Filters":["string","split","list"]
        },
        {
            "Name": "RIGHTWORD",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Given an input text, a maximum length, and a delimiter, will return the longest portion of the input text (starting from the end) that is not longer than the maximum length AND is truncated at an instance of the delimiter",
            "ExampleUsage": "RIGHTWORD(\"The quick brown fox\",10,\" \")",
            "ExampleOutput": "brown fox",
            "Filters":["string","substring","word-boundary"]
        },
        {
            "Name": "RTRIM",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Removes all whitespace characters from the end of a text string.",
            "ExampleUsage": "RTRIM(\"&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;toast&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;\")",
            "ExampleOutput": "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;toast",
            "Filters":["string","trim"]
        },
        {
            "Name": "SELECTCASE",
            "GroupName": "stringFuncGroup",
            "Category": "Programming",
            "Description": "Evaluates up to 5 true/false conditions and returns the corresponding value for the first condition that is true, or a specified default value.",
            "ExampleUsage": "SELECTCASE(condition1, value1, condition2, value2, ... condition_n, value_n, default_value)",
            "ExampleOutput": "",
            "Filters":["logic","multi-branch"]
        },
        {
            "Name": "SETCONTEXTVALUE",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Sets a value for the current context.  Always uses uppercase for the key.",
            "ExampleUsage": "SETCONTEXTVALUE('KEY', 'value')",
            "ExampleOutput": "",
            "Filters":["context","context-write"]
        },
        {
            "Name": "SORTNUMBERS",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Given a separator character, a direction (ascending or descending), and an input string, returns the numerically sorted input string.",
            "ExampleUsage": "SORTNUMBERS(\"|\", \"a\", \"17|1|-16|100.5\")",
            "ExampleOutput": "\"-16|1|17|100.5\"",
            "Filters":["list","sort","math"]
        },
        {
            "Name": "SORTSTRINGS",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Given a separator character, a direction (ascending or descending), and an input string, returns the alphabetically sorted input string.",
            "ExampleUsage": "SORTSTRINGS(\"|\", \"descending\", \"one|two|three|four\")",
            "ExampleOutput": "\"two|three|one|four\"",
            "Filters":["list","sort","string"]
        },
        {
            "Name": "STARTSWITH",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Returns a true/false value indicating whether the passed text starts with the passed string",
            "ExampleUsage": "STARTSWITH($itemtitle, \"Hat\")",
            "ExampleOutput": "True",
            "Filters":["string","logic","search"]
        },
        {
            "Name": "STRIPHTML",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Removes tags of the form &lt;tag&gt; from text.",
            "ExampleUsage": "STRIPHTML(\"&lt;b&gt;Hello&lt;/b&gt;\")",
            "ExampleOutput": "Hello",
            "Filters":["transform","url-html","sanitize"]
        },
        {
            "Name": "TOLOWER",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Converts text to lower case.",
            "ExampleUsage": "TOLOWER(\"My Cat\")",
            "ExampleOutput": "my cat",
            "Filters":["transform","case"]
        },
        {
            "Name": "TONUMBER",
            "GroupName": "exprGroup",
            "Category": "String Functions",
            "Description": "Used for locales where the decimal separator is a comma, to convert attribute values to numbers for arithmetic calculations.",
            "ExampleUsage": "TONUMBER($attr)",
            "ExampleOutput": "",
            "Filters":["math","convert","locale"]
        },
        {
            "Name": "TOUPPER",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Converts text to upper case.",
            "ExampleUsage": "TOUPPER(\"My Cat\")",
            "ExampleOutput": "MY CAT",
            "Filters":["transform","case"]
        },
        {
            "Name": "TRANSLIT",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Converts characters with diacritic marks to their un-marked form",
            "ExampleUsage": "TRANSLIT(\"âãäåçèéêë\")",
            "ExampleOutput": "aaaaceeee",
            "Filters":["transform"]
        },
        {
            "Name": "TRIM",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Removes all whitespace characters from the beginning and end of a text string.",
            "ExampleUsage": "TRIM(\"&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;toast&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;\")",
            "ExampleOutput": "toast",
            "Filters":["string","trim"]
        },
        {
            "Name": "URLENCODE",
            "GroupName": "stringFuncGroup",
            "Category": "String Functions",
            "Description": "Encodes a string to appear in a URL",
            "ExampleUsage": "URLENCODE(\"Home And Garden\")<br/>URLENCODE(\"Home&Garden\")",
            "ExampleOutput": "Home%20And%20Garden<br/>\"Home%26Garden\"",
            "Filters":["transform","url-html","encode"]
        }
        ]
        if filters:
            filters = [f.lower() for f in filters]
            data = [
                f for f in data
                if "Filters" in f and any(tag.lower() in filters for tag in f["Filters"])
            ]

        return BackendResponse(
            success=True,
            entity="AvailableFunctions",
            message="Available functions retrieved successfully.",
            data=data
        )