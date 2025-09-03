# from enum import Enum
# import random
# from typing import Dict, Any, Optional

# from models.BackendResponse import BackendResponse
# from models.Parameter import Parameter

# class MockBackend:
#     """Mock backend to simulate API responses"""
    
#     @staticmethod
#     def execute_action(action_name: str, parameters: list[Parameter]) -> BackendResponse:
#         """Simulate backend execution of actions"""

#         def get_param(name: str, default: str = "Unknown") -> str:
#             param = next((p for p in parameters if p.field == name), None)
#             return param.value if param else default

#         if action_name == "CreateCampaign":
#             campaign_name = get_param("campaign_name")
#             return BackendResponse(
#                 success=True,
#                 entity="campaign",
#                 message=f"Campaign '{campaign_name}' created successfully",
#                 data={
#                     "campaign_id": "CMP_"  + str(random.randint(10, 999)),
#                     "status": "active",
#                     "created_at": "2025-06-10T10:30:00Z"
#                 }
#             )
#         if action_name == "SetCampaignStatus":
#             campaign_id = get_param("campaign_id")
#             campaign_status = get_param("campaign_status")
#             return BackendResponse(
#                 success=True,
#                 entity="campaign",
#                 message=f"Campaign '{campaign_id}' set to {campaign_status}",
#                 data={
#                     "campaign_id": "CMP_"  +campaign_id,
#                     "status": campaign_status
#                 }
#             )
#         elif action_name == "CreateKeyword":
#             keyword_name = get_param("keyword_name")
#             return BackendResponse(
#                 success=True,
#                 entity="keyword",
#                 message=f"Target '{keyword_name}' created successfully",
#                 data={
#                     "kw_id": "KW_" + str(random.randint(10, 999)),
#                     "products_count": 0
#                 }
#             )
#         elif action_name == "CreateAdGroup":
#             adgroup_name = get_param("adgroup_name")
#             return BackendResponse(
#                 success=True,
#                 entity="keyword",
#                 message=f"Ad group '{adgroup_name}' created successfully",
#                 data={
#                     "adg_id": "ADG_" + str(random.randint(10, 999)),
#                     "status": "Active",
#                     "products_count": 0
#                 }
#             )
#         elif action_name == "CreateAd":
#             return BackendResponse(
#                 success=True,
#                 entity="SystemMessage",
#                 message=f"Products successfully added to Ad Group",
#                 data={
#                 }
#             )
#         elif action_name == "CreateNegativeKeyword":
#             keyword_name = get_param("keyword_name")
#             return BackendResponse(
#                 success=True,
#                 entity="negative_keyword",
#                 message=f"Negative Target '{keyword_name}' created successfully",
#                 data={
#                     "nkw_id": "NKW_" + str(random.randint(10, 999))
#                 }
#             )
#         elif action_name == "GetProducts":
#             return BackendResponse(
#             success=True,
#             message=f"", 
#             entity="product",
#             data=[
#                         {
#                             "product_asin": 1,
#                             "product_name": "Beach Umbrella",
#                             "price": 39.99,
#                             "stock_quantity": 75
#                         },
#                         {
#                             "product_asin": 2,
#                             "product_name": "Waterproof Cooler Bag",
#                             "price": 29.99,
#                             "stock_quantity": 120
#                         },
#                         {
#                             "product_asin": 3,
#                             "product_name": "Portable Camping Stove",
#                             "price": 45.99,
#                             "stock_quantity": 60
#                         },
#                         {
#                             "product_asin": 4,
#                             "product_name": "Sleeping Bag",
#                             "price": 89.99,
#                             "stock_quantity": 40
#                         },
#                         {
#                             "product_asin": 5,
#                             "product_name": "Adjustable Office Desk",
#                             "price": 299.99,
#                             "stock_quantity": 30
#                         },
#                         {
#                             "product_asin": 6,
#                             "product_name": "Ergonomic Chair",
#                             "price": 199.99,
#                             "stock_quantity": 50
#                         },
#                         {
#                             "product_asin": 7,
#                             "product_name": "Air Fryer",
#                             "price": 89.99,
#                             "stock_quantity": 80
#                         },
#                         {
#                             "product_asin": 8,
#                             "product_name": "Chef’s Knife Set",
#                             "price": 79.99,
#                             "stock_quantity": 60
#                         },
#                         {
#                             "product_asin": 9,
#                             "product_name": "Yoga Mat",
#                             "price": 25.99,
#                             "stock_quantity": 150
#                         },
#                         {
#                             "product_asin": 10,
#                             "product_name": "Adjustable Dumbbell Set",
#                             "price": 149.99,
#                             "stock_quantity": 40
#                         }
#                 ]
#             )
        
#         else:
#             return BackendResponse(
#                 False,
#                 f"Unknown action: {action_name}",
#                 None,
#                 "INVALID_ACTION"
#             )
