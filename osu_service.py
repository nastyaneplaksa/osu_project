from ossapi import Ossapi, RankingType
import config


api = Ossapi(config.OSU_CLIENT_ID, config.OSU_CLIENT_SECRET)


def get_user_info(username):
    user = api.user(username)

    return {
        "username": user.username,
        "country_code": user.country.code if user.country else "XX",
        "pp": user.statistics.pp if user.statistics else None,
        "global_rank": user.statistics.global_rank if user.statistics else None,
        "country_rank": user.statistics.country_rank if user.statistics else None,
    }


def get_world_top(limit=10):
    response = api.ranking("osu", RankingType.PERFORMANCE)
    result = []

    for item in response.ranking[:limit]:
        result.append({
            "username": item.user.username,
            "global_rank": item.global_rank
        })

    return result


def get_country_top(country_code="RU", limit=10):
    response = api.ranking("osu", RankingType.PERFORMANCE, country=country_code)
    result = []

    for item in response.ranking[:limit]:
        result.append({
            "username": item.user.username,
            "global_rank": item.global_rank
        })

    return result

