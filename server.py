#!/usr/bin/env python3
"""
TikTok Ads MCP Server — Smart+ TRAFFIC Campaigns
==================================================
Standalone MCP server for TikTok Marketing API v1.3.
Handles campaign creation, targeting search, creative management,
reporting, and bulk status updates for Smart+ TRAFFIC objective.

Usage:
  TIKTOK_ACCESS_TOKEN=<token> TIKTOK_ADVERTISER_ID=<id> python server.py
"""

from __future__ import annotations

import json
import os
from typing import Any
import urllib.request
import urllib.error
from urllib.parse import urlencode

from mcp.server.fastmcp import FastMCP

# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 1: HTTP CLIENT
# ═══════════════════════════════════════════════════════════════════════════════

BASE_URL = os.environ.get("TIKTOK_API_BASE_URL", "https://sandbox-ads.tiktok.com/open_api/v1.3")


class TikTokAdsAPIError(Exception):
    def __init__(self, status: int, body: dict):
        self.status = status
        self.body = body
        code = body.get("code", "")
        msg = body.get("message", json.dumps(body))
        super().__init__(f"TikTok API error {code}: {msg}")


class TikTokAdsClient:
    """Stateless HTTP client for TikTok Business API v1.3."""

    def __init__(
        self,
        access_token: str | None = None,
        advertiser_id: str | None = None,
    ):
        self.access_token = access_token or os.environ.get("TIKTOK_ACCESS_TOKEN", "")
        self.advertiser_id = advertiser_id or os.environ.get("TIKTOK_ADVERTISER_ID", "")

    def _request(self, method: str, path: str, params: dict | None = None, data: dict | None = None) -> dict:
        url = f"{BASE_URL}{path}"
        headers = {
            "Access-Token": self.access_token,
            "Content-Type": "application/json",
        }

        if method == "GET":
            if params:
                url = f"{url}?{urlencode(params, doseq=True)}"
            body_bytes = None
        else:
            body_bytes = json.dumps(data or {}).encode()

        req = urllib.request.Request(url, data=body_bytes, method=method, headers=headers)

        try:
            with urllib.request.urlopen(req) as resp:
                result = json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            body = json.loads(e.read().decode()) if e.fp else {}
            raise TikTokAdsAPIError(e.code, body) from e

        if result.get("code") and result["code"] != 0:
            raise TikTokAdsAPIError(result["code"], result)

        return result

    # ─── Smart+ Campaign ──────────────────────────────────────────────────

    def create_campaign(self, params: dict[str, Any]) -> dict:
        params["advertiser_id"] = self.advertiser_id
        params.setdefault("objective_type", "TRAFFIC")
        return self._request("POST", "/smart_plus/campaign/create/", data=params)

    def update_campaign(self, campaign_id: str, params: dict[str, Any]) -> dict:
        params["advertiser_id"] = self.advertiser_id
        params["campaign_id"] = campaign_id
        return self._request("POST", "/smart_plus/campaign/update/", data=params)

    def get_campaign(self, campaign_id: str) -> dict:
        return self._request("GET", "/smart_plus/campaign/get/", params={
            "advertiser_id": self.advertiser_id,
            "campaign_id": campaign_id,
        })

    def list_campaigns(self, page: int = 1, page_size: int = 50, status_filter: list[str] | None = None) -> dict:
        params: dict[str, Any] = {
            "advertiser_id": self.advertiser_id,
            "page": page,
            "page_size": page_size,
        }
        if status_filter:
            params["filtering"] = json.dumps({"status": status_filter})
        return self._request("GET", "/campaign/get/", params=params)

    # ─── Smart+ Ad Group ──────────────────────────────────────────────────

    def create_ad_group(self, params: dict[str, Any]) -> dict:
        params["advertiser_id"] = self.advertiser_id
        return self._request("POST", "/smart_plus/adgroup/create/", data=params)

    def update_ad_group(self, adgroup_id: str, params: dict[str, Any]) -> dict:
        params["advertiser_id"] = self.advertiser_id
        params["adgroup_id"] = adgroup_id
        return self._request("POST", "/smart_plus/adgroup/update/", data=params)

    def get_ad_group(self, adgroup_id: str) -> dict:
        return self._request("GET", "/smart_plus/adgroup/get/", params={
            "advertiser_id": self.advertiser_id,
            "adgroup_id": adgroup_id,
        })

    def list_ad_groups(self, campaign_id: str | None = None, page: int = 1, page_size: int = 50) -> dict:
        params: dict[str, Any] = {
            "advertiser_id": self.advertiser_id,
            "page": page,
            "page_size": page_size,
        }
        if campaign_id:
            params["filtering"] = json.dumps({"campaign_ids": [campaign_id]})
        return self._request("GET", "/adgroup/get/", params=params)

    # ─── Smart+ Ad ────────────────────────────────────────────────────────

    def create_ad(self, params: dict[str, Any]) -> dict:
        params["advertiser_id"] = self.advertiser_id
        return self._request("POST", "/smart_plus/ad/create/", data=params)

    def update_ad(self, ad_id: str, params: dict[str, Any]) -> dict:
        params["advertiser_id"] = self.advertiser_id
        params["ad_id"] = ad_id
        return self._request("POST", "/smart_plus/ad/update/", data=params)

    def get_ad(self, ad_id: str) -> dict:
        return self._request("GET", "/smart_plus/ad/get/", params={
            "advertiser_id": self.advertiser_id,
            "ad_id": ad_id,
        })

    def list_ads(self, adgroup_id: str | None = None, page: int = 1, page_size: int = 50) -> dict:
        params: dict[str, Any] = {
            "advertiser_id": self.advertiser_id,
            "page": page,
            "page_size": page_size,
        }
        if adgroup_id:
            params["filtering"] = json.dumps({"adgroup_ids": [adgroup_id]})
        return self._request("GET", "/ad/get/", params=params)

    # ─── Reporting ────────────────────────────────────────────────────────

    def get_insights(
        self,
        data_level: str = "AUCTION_CAMPAIGN",
        start_date: str = "",
        end_date: str = "",
        dimensions: list[str] | None = None,
        metrics: list[str] | None = None,
        campaign_ids: list[str] | None = None,
        page: int = 1,
        page_size: int = 100,
    ) -> dict:
        default_metrics = [
            "spend", "impressions", "clicks", "cpc", "cpm", "ctr",
            "reach", "frequency", "conversion", "cost_per_conversion",
            "result", "cost_per_result",
        ]
        payload: dict[str, Any] = {
            "advertiser_id": self.advertiser_id,
            "report_type": "BASIC",
            "data_level": data_level,
            "dimensions": dimensions or ["campaign_id", "stat_time_day"],
            "metrics": metrics or default_metrics,
            "start_date": start_date,
            "end_date": end_date,
            "page": page,
            "page_size": page_size,
        }
        if campaign_ids:
            payload["filtering"] = {"campaign_ids": campaign_ids}
        return self._request("POST", "/report/integrated/get/", data=payload)

    # ─── Targeting Search ─────────────────────────────────────────────────

    def search_locations(self, query: str, level: str = "CITY") -> dict:
        return self._request("GET", "/targeting/search/", params={
            "advertiser_id": self.advertiser_id,
            "objective_type": "TRAFFIC",
            "scene": "GEO",
            "keyword": query,
            "level": level,
        })

    def search_interest_categories(self, query: str = "") -> dict:
        params: dict[str, Any] = {
            "advertiser_id": self.advertiser_id,
            "objective_type": "TRAFFIC",
        }
        if query:
            params["keyword"] = query
        return self._request("GET", "/targeting/interest_category/get/", params=params)

    def search_action_categories(self, query: str = "") -> dict:
        params: dict[str, Any] = {
            "advertiser_id": self.advertiser_id,
            "objective_type": "TRAFFIC",
        }
        if query:
            params["keyword"] = query
        return self._request("GET", "/targeting/action_category/get/", params=params)

    # ─── Creative Assets ──────────────────────────────────────────────────

    def list_videos(self, page: int = 1, page_size: int = 20) -> dict:
        return self._request("GET", "/file/video/ad/search/", params={
            "advertiser_id": self.advertiser_id,
            "page": page,
            "page_size": page_size,
        })

    def list_images(self, page: int = 1, page_size: int = 20) -> dict:
        return self._request("GET", "/file/image/ad/search/", params={
            "advertiser_id": self.advertiser_id,
            "page": page,
            "page_size": page_size,
        })

    def list_apps(self) -> dict:
        return self._request("GET", "/app/list/", params={
            "advertiser_id": self.advertiser_id,
        })

    # ─── Identity ─────────────────────────────────────────────────────────

    def list_identities(self, identity_type: str | None = None) -> dict:
        params: dict[str, Any] = {"advertiser_id": self.advertiser_id}
        if identity_type:
            params["identity_type"] = identity_type
        return self._request("GET", "/identity/get/", params=params)

    # ─── Account ──────────────────────────────────────────────────────────

    def get_advertiser_info(self) -> dict:
        return self._request("GET", "/advertiser/info/", params={
            "advertiser_ids": json.dumps([self.advertiser_id]),
        })

    # ─── Batch Status Update ──────────────────────────────────────────────

    def update_campaign_status(self, campaign_ids: list[str], status: str) -> dict:
        return self._request("POST", "/campaign/status/update/", data={
            "advertiser_id": self.advertiser_id,
            "campaign_ids": campaign_ids,
            "opt_status": status,
        })

    def update_adgroup_status(self, adgroup_ids: list[str], status: str) -> dict:
        return self._request("POST", "/adgroup/status/update/", data={
            "advertiser_id": self.advertiser_id,
            "adgroup_ids": adgroup_ids,
            "opt_status": status,
        })

    def update_ad_status(self, ad_ids: list[str], status: str) -> dict:
        return self._request("POST", "/ad/status/update/", data={
            "advertiser_id": self.advertiser_id,
            "ad_ids": ad_ids,
            "opt_status": status,
        })


# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 2: SCHEMAS & VALIDATION
# ═══════════════════════════════════════════════════════════════════════════════

PROMOTION_TYPES = ["WEBSITE", "APP_ANDROID", "APP_IOS"]

OPTIMIZATION_GOALS_BY_PROMOTION = {
    "WEBSITE": ["CLICK", "TRAFFIC_LANDING_PAGE_VIEW", "ENGAGEMENT_SESSION", "SHOW"],
    "APP_ANDROID": ["CLICK", "DESTINATION_VISIT", "SHOW"],
    "APP_IOS": ["CLICK", "DESTINATION_VISIT", "SHOW"],
}

BILLING_BY_GOAL = {
    "CLICK": "CPC",
    "TRAFFIC_LANDING_PAGE_VIEW": "OCPM",
    "ENGAGEMENT_SESSION": "OCPM",
    "DESTINATION_VISIT": "OCPM",
    "SHOW": "CPM",
}

BID_TYPES = ["BID_TYPE_NO_BID", "BID_TYPE_CUSTOM"]

BUDGET_MODES = [
    "BUDGET_MODE_TOTAL",
    "BUDGET_MODE_DYNAMIC_DAILY_BUDGET",
    "BUDGET_MODE_INFINITE",
    "BUDGET_MODE_DAY",
]

SCHEDULE_TYPES = ["SCHEDULE_FROM_NOW", "SCHEDULE_START_END"]

PLACEMENTS = ["PLACEMENT_TIKTOK", "PLACEMENT_PANGLE", "PLACEMENT_GLOBAL_APP_BUNDLE"]

GENDERS = ["GENDER_UNLIMITED", "GENDER_MALE", "GENDER_FEMALE"]

AGE_GROUPS = [
    "AGE_13_17", "AGE_18_24", "AGE_25_34",
    "AGE_35_44", "AGE_45_54", "AGE_55_64", "AGE_65_UP",
]

IDENTITY_TYPES = ["CUSTOMIZED_USER", "AUTH_CODE", "TT_USER", "BC_AUTH_TT"]

STATUS_OPTIONS = ["ENABLE", "DISABLE", "DELETE"]

TT_CAMPAIGN_SCHEMA = {
    "campaign_name": {"type": "str", "required": True, "description": "Campaign name"},
    "objective_type": {"type": "str", "required": True, "fixed": "TRAFFIC"},
    "budget_optimize_on": {"type": "bool", "required": True, "default": False, "description": "CBO on/off"},
    "budget_mode": {"type": "str", "required": True, "enum": BUDGET_MODES},
    "budget": {"type": "float", "required": False, "description": "Budget amount (required when CBO is on)"},
    "special_industries": {"type": "list[str]", "required": False},
}

TT_AD_GROUP_SCHEMA = {
    "adgroup_name": {"type": "str", "required": True},
    "campaign_id": {"type": "str", "required": True},
    "promotion_type": {"type": "str", "required": True, "default": "WEBSITE", "enum": PROMOTION_TYPES},
    "app_id": {"type": "str", "required": False, "description": "Required for APP_ANDROID/APP_IOS"},
    "optimization_goal": {"type": "str", "required": True, "default": "CLICK"},
    "billing_event": {"type": "str", "required": True, "description": "Auto-derived from optimization_goal"},
    "bid_type": {"type": "str", "required": True, "default": "BID_TYPE_NO_BID", "enum": BID_TYPES},
    "bid_price": {"type": "float", "required": False},
    "conversion_bid_price": {"type": "float", "required": False},
    "budget_mode": {"type": "str", "required": False, "enum": BUDGET_MODES},
    "budget": {"type": "float", "required": False},
    "schedule_type": {"type": "str", "required": True, "default": "SCHEDULE_FROM_NOW", "enum": SCHEDULE_TYPES},
    "schedule_start_time": {"type": "str", "required": False},
    "schedule_end_time": {"type": "str", "required": False},
    "targeting_optimization_mode": {"type": "str", "required": True, "default": "MANUAL"},
    "location_ids": {"type": "list[str]", "required": True},
    "age_groups": {"type": "list[str]", "required": False, "enum": AGE_GROUPS},
    "gender": {"type": "str", "required": False, "default": "GENDER_UNLIMITED", "enum": GENDERS},
    "languages": {"type": "list[str]", "required": False},
    "interest_category_v2": {"type": "list[str]", "required": False},
    "action_categories": {"type": "list[object]", "required": False},
    "placement_type": {"type": "str", "required": False, "default": "PLACEMENT_TYPE_NORMAL"},
    "placements": {"type": "list[str]", "required": False, "enum": PLACEMENTS},
    "comment_disabled": {"type": "bool", "required": False, "default": False},
    "share_disabled": {"type": "bool", "required": False, "default": False},
    "video_download_disabled": {"type": "bool", "required": False, "default": False},
}

TT_AD_SCHEMA = {
    "ad_name": {"type": "str", "required": False},
    "adgroup_id": {"type": "str", "required": True},
    "identity_type": {"type": "str", "required": True, "enum": IDENTITY_TYPES},
    "identity_id": {"type": "str", "required": True},
    "creative_list": {"type": "list[object]", "required": True},
    "ad_text_list": {"type": "list[object]", "required": False},
    "landing_page_url_list": {"type": "list[object]", "required": False},
    "deeplink_list": {"type": "list[object]", "required": False},
    "call_to_action_id": {"type": "str", "required": False},
    "click_tracking_url": {"type": "str", "required": False},
    "dark_post_status": {"type": "str", "required": False, "default": "OFF"},
}

TT_TRAFFIC_REFERENCE = {
    "objective": "TRAFFIC",
    "platform": "tiktok",
    "campaign": TT_CAMPAIGN_SCHEMA,
    "ad_group": TT_AD_GROUP_SCHEMA,
    "ad": TT_AD_SCHEMA,
    "promotion_types": PROMOTION_TYPES,
    "optimization_goals_by_promotion": OPTIMIZATION_GOALS_BY_PROMOTION,
    "billing_by_goal": BILLING_BY_GOAL,
    "bid_types": BID_TYPES,
    "budget_modes": BUDGET_MODES,
    "placements": PLACEMENTS,
    "genders": GENDERS,
    "age_groups": AGE_GROUPS,
    "identity_types": IDENTITY_TYPES,
    "schedule_types": SCHEDULE_TYPES,
}


def validate_tt_campaign(data: dict[str, Any]) -> list[str]:
    errors = []
    if not data.get("campaign_name"):
        errors.append("campaign_name is required.")
    if data.get("objective_type") != "TRAFFIC":
        errors.append("objective_type must be TRAFFIC.")
    cbo = data.get("budget_optimize_on", False)
    mode = data.get("budget_mode", "")
    if cbo:
        if mode not in ("BUDGET_MODE_TOTAL", "BUDGET_MODE_DYNAMIC_DAILY_BUDGET"):
            errors.append(f"CBO requires BUDGET_MODE_TOTAL or BUDGET_MODE_DYNAMIC_DAILY_BUDGET, got: {mode}")
        if not data.get("budget"):
            errors.append("CBO requires a budget amount.")
    else:
        if mode and mode not in ("BUDGET_MODE_INFINITE", "BUDGET_MODE_DAY", "BUDGET_MODE_TOTAL"):
            errors.append(f"Non-CBO budget_mode must be BUDGET_MODE_INFINITE, BUDGET_MODE_DAY, or BUDGET_MODE_TOTAL, got: {mode}")
    return errors


def validate_tt_ad_group(data: dict[str, Any], campaign: dict[str, Any] | None = None) -> list[str]:
    errors = []
    if not data.get("adgroup_name"):
        errors.append("adgroup_name is required.")
    if not data.get("campaign_id"):
        errors.append("campaign_id is required.")
    promo = data.get("promotion_type", "WEBSITE")
    if promo not in PROMOTION_TYPES:
        errors.append(f"Invalid promotion_type: {promo}")
    if promo in ("APP_ANDROID", "APP_IOS") and not data.get("app_id"):
        errors.append(f"app_id is required for promotion_type {promo}.")
    goal = data.get("optimization_goal", "CLICK")
    allowed_goals = OPTIMIZATION_GOALS_BY_PROMOTION.get(promo, [])
    if goal not in allowed_goals:
        errors.append(f"optimization_goal {goal} not valid for {promo}. Allowed: {allowed_goals}")
    placements = data.get("placements", ["PLACEMENT_TIKTOK"])
    if goal == "DESTINATION_VISIT" and placements != ["PLACEMENT_TIKTOK"]:
        errors.append("DESTINATION_VISIT requires placements = [PLACEMENT_TIKTOK].")
    if goal == "SHOW" and placements != ["PLACEMENT_PANGLE"]:
        errors.append("SHOW requires placements = [PLACEMENT_PANGLE].")
    bid_type = data.get("bid_type", "BID_TYPE_NO_BID")
    if bid_type == "BID_TYPE_CUSTOM":
        if goal in ("CLICK", "SHOW") and not data.get("bid_price"):
            errors.append(f"bid_price required for BID_TYPE_CUSTOM with {goal}.")
        if goal in ("TRAFFIC_LANDING_PAGE_VIEW", "ENGAGEMENT_SESSION", "DESTINATION_VISIT") and not data.get("conversion_bid_price"):
            errors.append(f"conversion_bid_price required for BID_TYPE_CUSTOM with {goal}.")
    if not data.get("location_ids"):
        errors.append("location_ids is required (use tt_search_locations to find IDs).")
    if data.get("schedule_type") == "SCHEDULE_START_END":
        if not data.get("schedule_start_time"):
            errors.append("schedule_start_time required for SCHEDULE_START_END.")
        if not data.get("schedule_end_time"):
            errors.append("schedule_end_time required for SCHEDULE_START_END.")
    return errors


def validate_tt_ad(data: dict[str, Any], ad_group: dict[str, Any] | None = None) -> list[str]:
    errors = []
    if not data.get("adgroup_id"):
        errors.append("adgroup_id is required.")
    if not data.get("identity_type"):
        errors.append("identity_type is required.")
    if not data.get("identity_id"):
        errors.append("identity_id is required.")
    if not data.get("creative_list"):
        errors.append("creative_list is required (at least one creative spec).")
    promo = ad_group.get("promotion_type", "WEBSITE") if ad_group else "WEBSITE"
    if promo == "WEBSITE" and not data.get("landing_page_url_list"):
        errors.append("landing_page_url_list is required for WEBSITE promotion.")
    return errors


# ═══════════════════════════════════════════════════════════════════════════════
# SECTION 3: MCP SERVER & TOOLS
# ═══════════════════════════════════════════════════════════════════════════════

mcp = FastMCP(
    "tiktok-ads",
    instructions=(
        "TikTok Ads Manager — Smart+ TRAFFIC campaigns. "
        "Create campaigns, ad groups, and ads from natural language. "
        "Search targeting (locations, interests, behaviors), manage creative assets, "
        "view reporting, list identities, and bulk-update entity status. "
        "All tools prefixed with tt_. Claude Code handles NL parsing."
    ),
)

_client: TikTokAdsClient | None = None


def get_client() -> TikTokAdsClient:
    global _client
    if _client is None:
        token = os.environ.get("TIKTOK_ACCESS_TOKEN", "")
        adv_id = os.environ.get("TIKTOK_ADVERTISER_ID", "")
        if not token:
            raise RuntimeError(
                "TIKTOK_ACCESS_TOKEN not set. Get one from TikTok for Business → "
                "Marketing API → App Management."
            )
        if not adv_id:
            raise RuntimeError(
                "TIKTOK_ADVERTISER_ID not set. Find it in TikTok Ads Manager."
            )
        _client = TikTokAdsClient(access_token=token, advertiser_id=adv_id)
    return _client


def _json_response(data: Any) -> str:
    return json.dumps(data, indent=2, default=str)


def _error_response(e: Exception) -> str:
    if isinstance(e, TikTokAdsAPIError):
        return _json_response({"error": str(e), "code": e.status, "details": e.body})
    return _json_response({"error": str(e)})


# ─── Schema & Validation ──────────────────────────────────────────────────────


@mcp.tool()
def tt_get_campaign_structure(section: str = "all") -> str:
    """
    Get TikTok Smart+ TRAFFIC field schema reference.

    Args:
        section: "all", "campaign", "ad_group", "ad", or "enums"
    """
    sections = {
        "campaign": TT_CAMPAIGN_SCHEMA,
        "ad_group": TT_AD_GROUP_SCHEMA,
        "ad": TT_AD_SCHEMA,
        "enums": {
            "promotion_types": TT_TRAFFIC_REFERENCE["promotion_types"],
            "optimization_goals_by_promotion": TT_TRAFFIC_REFERENCE["optimization_goals_by_promotion"],
            "billing_by_goal": TT_TRAFFIC_REFERENCE["billing_by_goal"],
            "bid_types": TT_TRAFFIC_REFERENCE["bid_types"],
            "budget_modes": TT_TRAFFIC_REFERENCE["budget_modes"],
            "placements": TT_TRAFFIC_REFERENCE["placements"],
            "genders": TT_TRAFFIC_REFERENCE["genders"],
            "age_groups": TT_TRAFFIC_REFERENCE["age_groups"],
            "identity_types": TT_TRAFFIC_REFERENCE["identity_types"],
        },
    }
    return _json_response(sections.get(section, TT_TRAFFIC_REFERENCE))


@mcp.tool()
def tt_validate_campaign_payload(payload: str) -> str:
    """
    Validate a full TikTok Smart+ TRAFFIC payload before creating.

    Args:
        payload: JSON with "campaign", "ad_group", "ad" keys
    """
    try:
        data = json.loads(payload)
    except json.JSONDecodeError as e:
        return _json_response({"valid": False, "errors": {"parse": [str(e)]}})

    campaign = data.get("campaign", {})
    ad_group = data.get("ad_group", {})
    ad = data.get("ad", {})

    ce = validate_tt_campaign(campaign)
    age = validate_tt_ad_group(ad_group, campaign)
    ade = validate_tt_ad(ad, ad_group)

    return _json_response({
        "valid": len(ce + age + ade) == 0,
        "errors": {"campaign": ce, "ad_group": age, "ad": ade},
        "total_errors": len(ce + age + ade),
    })


# ─── Targeting Search ─────────────────────────────────────────────────────────


@mcp.tool()
def tt_search_locations(query: str, level: str = "CITY") -> str:
    """
    Search TikTok geo targeting locations.

    Args:
        query: Location name (e.g. "New York", "Japan")
        level: COUNTRY, PROVINCE, CITY, COUNTY, or DMA
    """
    try:
        result = get_client().search_locations(query, level)
        return _json_response(result)
    except Exception as e:
        return _error_response(e)


@mcp.tool()
def tt_search_interests(query: str = "") -> str:
    """
    Search TikTok interest categories for targeting.

    Args:
        query: Optional keyword to filter (e.g. "fashion", "gaming")
    """
    try:
        result = get_client().search_interest_categories(query)
        return _json_response(result)
    except Exception as e:
        return _error_response(e)


@mcp.tool()
def tt_search_behaviors(query: str = "") -> str:
    """
    Search TikTok behavior/action categories for targeting.

    Args:
        query: Optional keyword (e.g. "video interaction", "creator")
    """
    try:
        result = get_client().search_action_categories(query)
        return _json_response(result)
    except Exception as e:
        return _error_response(e)


# ─── Campaign CRUD ─────────────────────────────────────────────────────────────


@mcp.tool()
def tt_create_campaign(params: str) -> str:
    """
    Create a TikTok Smart+ TRAFFIC campaign.

    Args:
        params: JSON with: campaign_name (required), budget_optimize_on (bool),
                budget_mode, budget (float). Objective is always TRAFFIC.
    """
    try:
        data = json.loads(params)
    except json.JSONDecodeError as e:
        return _json_response({"error": f"Invalid JSON: {e}"})

    data.setdefault("objective_type", "TRAFFIC")
    errors = validate_tt_campaign(data)
    if errors:
        return _json_response({"error": "Validation failed", "errors": errors})

    try:
        result = get_client().create_campaign(data)
        return _json_response({"success": True, **result})
    except Exception as e:
        return _error_response(e)


@mcp.tool()
def tt_create_ad_group(params: str) -> str:
    """
    Create a TikTok Smart+ TRAFFIC ad group.

    Args:
        params: JSON with: adgroup_name, campaign_id, promotion_type, optimization_goal,
                bid_type, location_ids, schedule_type. Billing auto-derived.
    """
    try:
        data = json.loads(params)
    except json.JSONDecodeError as e:
        return _json_response({"error": f"Invalid JSON: {e}"})

    goal = data.get("optimization_goal", "CLICK")
    data["billing_event"] = BILLING_BY_GOAL.get(goal, "CPC")
    data.setdefault("targeting_optimization_mode", "MANUAL")

    errors = validate_tt_ad_group(data)
    if errors:
        return _json_response({"error": "Validation failed", "errors": errors})

    try:
        result = get_client().create_ad_group(data)
        return _json_response({"success": True, **result})
    except Exception as e:
        return _error_response(e)


@mcp.tool()
def tt_create_ad(params: str) -> str:
    """
    Create a TikTok Smart+ TRAFFIC ad.

    Args:
        params: JSON with: adgroup_id, identity_type, identity_id, creative_list.
                For websites: include landing_page_url_list. Optional: ad_text_list.
    """
    try:
        data = json.loads(params)
    except json.JSONDecodeError as e:
        return _json_response({"error": f"Invalid JSON: {e}"})

    errors = validate_tt_ad(data)
    if errors:
        return _json_response({"error": "Validation failed", "errors": errors})

    try:
        result = get_client().create_ad(data)
        return _json_response({"success": True, **result})
    except Exception as e:
        return _error_response(e)


# ─── Read Entities ─────────────────────────────────────────────────────────────


@mcp.tool()
def tt_get_campaign(campaign_id: str) -> str:
    """
    Get a TikTok campaign by ID.

    Args:
        campaign_id: The campaign ID
    """
    try:
        result = get_client().get_campaign(campaign_id)
        return _json_response(result)
    except Exception as e:
        return _error_response(e)


@mcp.tool()
def tt_get_ad_groups(campaign_id: str = "", adgroup_id: str = "") -> str:
    """
    Get TikTok ad groups. Provide adgroup_id for a specific one, or campaign_id to list all in a campaign.

    Args:
        campaign_id: Filter by campaign (lists all ad groups in it)
        adgroup_id: Get a specific ad group by ID
    """
    try:
        client = get_client()
        if adgroup_id:
            result = client.get_ad_group(adgroup_id)
        else:
            result = client.list_ad_groups(campaign_id=campaign_id or None)
        return _json_response(result)
    except Exception as e:
        return _error_response(e)


@mcp.tool()
def tt_get_ads(adgroup_id: str = "", ad_id: str = "") -> str:
    """
    Get TikTok ads. Provide ad_id for a specific one, or adgroup_id to list all in an ad group.

    Args:
        adgroup_id: Filter by ad group (lists all ads in it)
        ad_id: Get a specific ad by ID
    """
    try:
        client = get_client()
        if ad_id:
            result = client.get_ad(ad_id)
        else:
            result = client.list_ads(adgroup_id=adgroup_id or None)
        return _json_response(result)
    except Exception as e:
        return _error_response(e)


@mcp.tool()
def tt_list_campaigns(page: int = 1) -> str:
    """
    List all TikTok campaigns for the advertiser.

    Args:
        page: Page number (default 1, 50 per page)
    """
    try:
        result = get_client().list_campaigns(page=page)
        return _json_response(result)
    except Exception as e:
        return _error_response(e)


# ─── Update Entities ──────────────────────────────────────────────────────────


@mcp.tool()
def tt_update_campaign(campaign_id: str, params: str) -> str:
    """
    Update a TikTok Smart+ campaign.

    Args:
        campaign_id: The campaign ID to update
        params: JSON with fields to update (e.g. campaign_name, budget, budget_mode)
    """
    try:
        data = json.loads(params)
    except json.JSONDecodeError as e:
        return _json_response({"error": f"Invalid JSON: {e}"})

    try:
        result = get_client().update_campaign(campaign_id, data)
        return _json_response({"success": True, **result})
    except Exception as e:
        return _error_response(e)


@mcp.tool()
def tt_update_ad_group(adgroup_id: str, params: str) -> str:
    """
    Update a TikTok Smart+ ad group.

    Args:
        adgroup_id: The ad group ID to update
        params: JSON with fields to update (e.g. budget, bid_price, schedule)
    """
    try:
        data = json.loads(params)
    except json.JSONDecodeError as e:
        return _json_response({"error": f"Invalid JSON: {e}"})

    try:
        result = get_client().update_ad_group(adgroup_id, data)
        return _json_response({"success": True, **result})
    except Exception as e:
        return _error_response(e)


@mcp.tool()
def tt_update_ad(ad_id: str, params: str) -> str:
    """
    Update a TikTok Smart+ ad.

    Args:
        ad_id: The ad ID to update
        params: JSON with fields to update
    """
    try:
        data = json.loads(params)
    except json.JSONDecodeError as e:
        return _json_response({"error": f"Invalid JSON: {e}"})

    try:
        result = get_client().update_ad(ad_id, data)
        return _json_response({"success": True, **result})
    except Exception as e:
        return _error_response(e)


# ─── Bulk Status Update ──────────────────────────────────────────────────────


@mcp.tool()
def tt_bulk_update_status(entity_type: str, entity_ids: str, status: str) -> str:
    """
    Enable, disable, or delete multiple TikTok entities.

    Args:
        entity_type: "campaign", "ad_group", or "ad"
        entity_ids: Comma-separated IDs
        status: ENABLE, DISABLE, or DELETE
    """
    if status not in STATUS_OPTIONS:
        return _json_response({"error": f"Invalid status: {status}. Use ENABLE, DISABLE, or DELETE."})

    ids = [eid.strip() for eid in entity_ids.split(",") if eid.strip()]
    if not ids:
        return _json_response({"error": "No entity IDs provided."})

    try:
        client = get_client()
        if entity_type == "campaign":
            result = client.update_campaign_status(ids, status)
        elif entity_type == "ad_group":
            result = client.update_adgroup_status(ids, status)
        elif entity_type == "ad":
            result = client.update_ad_status(ids, status)
        else:
            return _json_response({"error": f"Unknown entity_type: {entity_type}"})
        return _json_response({"success": True, "new_status": status, "count": len(ids), **result})
    except Exception as e:
        return _error_response(e)


# ─── Insights / Reporting ─────────────────────────────────────────────────────


@mcp.tool()
def tt_get_insights(
    start_date: str,
    end_date: str,
    data_level: str = "AUCTION_CAMPAIGN",
    campaign_ids: str = "",
) -> str:
    """
    Get TikTok campaign performance data (spend, impressions, clicks, conversions, etc.).

    Args:
        start_date: YYYY-MM-DD
        end_date: YYYY-MM-DD
        data_level: AUCTION_CAMPAIGN, AUCTION_ADGROUP, or AUCTION_AD
        campaign_ids: Optional comma-separated campaign IDs to filter
    """
    try:
        cids = [c.strip() for c in campaign_ids.split(",") if c.strip()] or None
        result = get_client().get_insights(
            data_level=data_level,
            start_date=start_date,
            end_date=end_date,
            campaign_ids=cids,
        )
        return _json_response(result)
    except Exception as e:
        return _error_response(e)


# ─── Account & Assets ─────────────────────────────────────────────────────────


@mcp.tool()
def tt_get_account_info() -> str:
    """Get TikTok advertiser account info (name, status, timezone, currency)."""
    try:
        result = get_client().get_advertiser_info()
        return _json_response(result)
    except Exception as e:
        return _error_response(e)


@mcp.tool()
def tt_list_creative_assets(asset_type: str = "video") -> str:
    """
    List TikTok creative assets (videos or images).

    Args:
        asset_type: "video" or "image"
    """
    try:
        client = get_client()
        if asset_type == "video":
            result = client.list_videos()
        elif asset_type == "image":
            result = client.list_images()
        else:
            return _json_response({"error": f"Unknown asset_type: {asset_type}"})
        return _json_response(result)
    except Exception as e:
        return _error_response(e)


@mcp.tool()
def tt_list_apps() -> str:
    """List apps registered with TikTok advertiser (needed for app_id in app promotion)."""
    try:
        result = get_client().list_apps()
        return _json_response(result)
    except Exception as e:
        return _error_response(e)


@mcp.tool()
def tt_list_identities(identity_type: str = "") -> str:
    """
    List TikTok identities available for ad delivery. Required for ad creation.

    Args:
        identity_type: Optional filter — CUSTOMIZED_USER, AUTH_CODE, TT_USER, or BC_AUTH_TT
    """
    try:
        result = get_client().list_identities(identity_type=identity_type or None)
        return _json_response(result)
    except Exception as e:
        return _error_response(e)


# ─── Run ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mcp.run(transport="stdio")
