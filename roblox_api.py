import requests
import socket
from datetime import datetime
import logging
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logging.basicConfig(level=logging.DEBUG)

# Configure session with improved retry logic and longer backoff
session = requests.Session()
retry_strategy = Retry(
    total=3,  # reduced number of retries to avoid long wait times
    backoff_factor=1,  # increased backoff factor
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET", "POST"],
    raise_on_status=False  # Don't raise exceptions on status - we'll handle them
)
adapter = HTTPAdapter(max_retries=retry_strategy)
session.mount("https://", adapter)


def resolve_dns(hostname):
    """Attempt to resolve DNS and return the IP address"""
    try:
        return socket.gethostbyname(hostname)
    except socket.gaierror:
        return None


def make_request(url, method="GET", json_data=None, timeout=10, max_retries=2):
    """Make a request with improved error handling"""
    hostname = url.split('/')[2]

    for attempt in range(max_retries):
        try:
            # Try to resolve DNS first
            if not resolve_dns(hostname):
                logging.warning(
                    f"DNS resolution failed for {hostname}, attempt {attempt + 1}"
                )
                if attempt == max_retries - 1:
                    return None
                time.sleep(1)
                continue

            if method == "POST":
                response = session.post(url, json=json_data, timeout=timeout)
            else:
                response = session.get(url, timeout=timeout)

            # Log the response for debugging
            logging.debug(
                f"Response from {url}: Status {response.status_code}")

            if response.status_code == 429:
                logging.warning(
                    f"Rate limit hit for {url}, waiting before retry")
                time.sleep(2**attempt)  # Exponential backoff
                continue

            if response.status_code != 200:
                logging.debug(f"Error response body: {response.text}")
                return None

            return response.json()
        except requests.exceptions.RequestException as e:
            logging.warning(f"Request failed: {str(e)}, attempt {attempt + 1}")
            if attempt == max_retries - 1:
                return None
            time.sleep(1)
    return None


def get_friends_info(user_id, limit=8):
    """Get user's friends list with basic info"""
    try:
        friends_data = make_request(
            f"https://friends.roblox.com/v1/users/{user_id}/friends?userSort=StatusFrequents&limit={limit}"
        )
        friends_list = []
        if friends_data and friends_data.get("data"):
            for friend in friends_data["data"]:
                friends_list.append({
                    "username":
                    friend.get("name"),
                    "display_name":
                    friend.get("displayName"),
                    "is_online":
                    friend.get("isOnline", False),
                    "profile_url":
                    f"https://www.roblox.com/users/{friend.get('id')}/profile"
                })
        return friends_list
    except Exception as e:
        logging.error(f"Error fetching friends info: {str(e)}")
        return []


def get_social_links(user_id):
    """Get user's social media links if available"""
    try:
        social_data = make_request(
            f"https://accountinformation.roblox.com/v1/users/{user_id}/social-links"
        )

        social_links = []
        if social_data:
            for link in social_data:
                social_links.append({
                    "type": link.get("type"),
                    "url": link.get("url"),
                    "title": link.get("title")
                })

        return social_links
    except Exception as e:
        logging.error(f"Error fetching social links: {str(e)}")
        return []


def get_limited_items(user_id):
    """Get user's limited items and their values"""
    try:
        # Get user's inventory items (limiteds)
        inventory_data = make_request(
            f"https://inventory.roblox.com/v1/users/{user_id}/assets/collectibles?limit=100&sortOrder=Desc"
        )

        total_value = 0
        limited_items = []

        if inventory_data and inventory_data.get("data"):
            for item in inventory_data["data"]:
                limited_items.append({
                    "name":
                    item.get("name", "Unknown Item"),
                    "asset_id":
                    item.get("assetId"),
                    "serial_number":
                    item.get("serialNumber"),
                    "recent_price":
                    item.get("recentAveragePrice", 0),
                    "original_price":
                    item.get("originalPrice", 0),
                })
                total_value += item.get("recentAveragePrice", 0)

        return {
            "total_value":
            total_value,
            "limited_count":
            len(limited_items),
            "limited_items":
            sorted(limited_items,
                   key=lambda x: x["recent_price"],
                   reverse=True)[:5]  # Top 5 most valuable
        }
    except Exception as e:
        logging.error(f"Error fetching limited items: {str(e)}")
        return {"total_value": 0, "limited_count": 0, "limited_items": []}


def get_user_info(username):
    """Get comprehensive user information with improved error handling"""
    try:
        logging.debug(f"Fetching user info for username: {username}")

        # First try getting user ID using the v1 API
        user_search = make_request(
            "https://users.roblox.com/v1/usernames/users",
            method="POST",
            json_data={
                "usernames": [username],
                "excludeBannedUsers": False
            })

        if not user_search or not user_search.get("data"):
            raise ValueError("User not found")

        # Find exact username match
        matching_user = next((user for user in user_search["data"]
                              if user["name"].lower() == username.lower()),
                             None)

        if not matching_user:
            raise ValueError("User not found")

        user_id = matching_user["id"]
        logging.debug(f"Found user ID: {user_id}")

        # Get detailed user info
        details = make_request(f"https://users.roblox.com/v1/users/{user_id}")
        if not details:
            raise ValueError("Could not fetch user details")

        # Get friend count with fallback
        friends_data = make_request(
            f"https://friends.roblox.com/v1/users/{user_id}/friends/count")
        friend_count = friends_data.get("count", 0) if friends_data else 0

        # Get user groups with fallback
        groups_data = make_request(
            f"https://groups.roblox.com/v2/users/{user_id}/groups/roles")
        owned_groups = []
        if groups_data and groups_data.get("data"):
            for group in groups_data["data"]:
                if group.get("role", {}).get("rank", 0) == 255:  # Owner rank
                    owned_groups.append(group["group"]["name"])

        # Get presence/online status with fallback
        presence_data = make_request(
            "https://presence.roblox.com/v1/presence/users",
            method="POST",
            json_data={"userIds": [user_id]})
        presence = (presence_data.get("userPresences", [{}])[0]
                    if presence_data and presence_data.get("userPresences")
                    else {})

        # Get badges with fallback
        badges_data = make_request(
            f"https://badges.roblox.com/v1/users/{user_id}/badges?limit=10&sortOrder=Desc"
        )
        recent_badges = []
        if badges_data and badges_data.get("data"):
            for badge in badges_data["data"]:
                recent_badges.append({
                    "name":
                    badge.get("name", "Unknown Badge"),
                    "description":
                    badge.get("description", ""),
                    "awarded_date":
                    badge.get("awardedDate")
                })

        # Get previous usernames with fallback
        previous_names_data = make_request(
            f"https://users.roblox.com/v1/users/{user_id}/username-history?limit=10&sortOrder=Desc"
        )
        previous_usernames = [
            name["name"] for name in previous_names_data.get("data", [])
        ] if previous_names_data else []

        # Build the response with fallback values
        response = {
            "username": matching_user["name"],
            "display_name": matching_user.get("displayName",
                                              matching_user["name"]),
            "id": user_id,
            "created_at": details.get("created",
                                      "Unknown").replace('Z', '+00:00'),
            "friend_count": friend_count,
            "description": details.get("description", ""),
            "is_banned": details.get("isBanned", False),
            "profile_url": f"https://www.roblox.com/users/{user_id}/profile",
            "presence": {
                "user_presence_type": presence.get("userPresenceType", 0),
                "last_online": presence.get("lastOnline"),
                "place_id": presence.get("placeId"),
                "root_place_id": presence.get("rootPlaceId"),
                "game_id": presence.get("gameId"),
                "universe_id": presence.get("universeId"),
            },
            "previous_usernames": previous_usernames,
            "recent_badges": recent_badges,
            "owned_groups": owned_groups,
            "has_premium": False,  # Default value
            "limiteds": {
                "total_value": 0,
                "total_items": 0,
                "valuable_items": []
            },
            "friends": [],
            "social_links": []
        }

        # Try to get premium status
        try:
            premium_data = make_request(
                f"https://premiumfeatures.roblox.com/v1/users/{user_id}/validate-membership"
            )
            response["has_premium"] = premium_data.get(
                "isPremium", False) if premium_data else False
        except:
            pass  # Keep default False value

        # Get additional data with fallback handling
        friends_list = get_friends_info(user_id)
        social_links = get_social_links(user_id)
        limiteds_data = get_limited_items(user_id)

        response["friends"] = friends_list
        response["social_links"] = social_links
        response["limiteds"]["total_value"] = limiteds_data["total_value"]
        response["limiteds"]["total_items"] = limiteds_data["limited_count"]
        response["limiteds"]["valuable_items"] = limiteds_data["limited_items"]

        # Format creation date
        try:
            created_at = datetime.fromisoformat(details["created"].replace(
                'Z', '+00:00'))
            response["created_at"] = created_at.strftime("%B %d, %Y")
        except:
            pass  #Keep default value

        return response

    except ValueError as e:
        logging.error(f"Value error: {str(e)}")
        raise Exception(str(e))
    except Exception as e:
        logging.error(f"Unexpected error: {str(e)}")
        raise Exception(
            "An unexpected error occurred. Please try again later.")
