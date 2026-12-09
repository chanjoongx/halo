"""Replacing the files of a public Hub repo is allowed for the trajectories dataset and the Space only, and only on
request."""

import pytest

from scripts.environments.hub import hub_repos


def test_replaceable_set_is_exactly_the_trajectories_and_the_space():
    assert {"chanjoongx/toolworlds-trajectories", "chanjoongx/toolworlds-demo"} == hub_repos.REPLACEABLE_PUBLIC
    assert {repo.split("/")[1] for repo in hub_repos.REPLACEABLE_PUBLIC} <= set(hub_repos.HUB_REPOS)


@pytest.mark.parametrize("name", sorted(hub_repos.HUB_REPOS) + ["toolworlds-base-trajectories", "elsewhere"])
def test_replace_public_refuses_every_other_repo(name):
    repo_id = f"{hub_repos.OWNER}/{name}"
    if repo_id in hub_repos.REPLACEABLE_PUBLIC:
        hub_repos.reject_public_replace(repo_id, True)
    else:
        with pytest.raises(RuntimeError, match="refusing to replace"):
            hub_repos.reject_public_replace(repo_id, True)
    hub_repos.reject_public_replace(repo_id, False)


def test_replace_public_refuses_another_owner():
    with pytest.raises(RuntimeError, match="refusing to replace"):
        hub_repos.reject_public_replace("someone/toolworlds-demo", True)
