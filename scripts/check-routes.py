"""Isolated compatibility check. JobSpy never gets an unrestricted transport."""

import json
import sys
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode

from jobspy import linkedin, seek
from jobspy.model import Country, ScraperInput

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from radar.http_client import AGENT, Client, FetchError, origin


# Permission covers public listings on the named boards. It does not extend
# to undocumented API calls or GraphQL on a different host.
class StopTransport(BaseException):
    pass


class Gate:
    def __init__(self, name, expected):
        self.name = name
        self.expected = expected
        self.result = None

    def get(self, url, params):
        assert origin(url) == self.expected
        client = Client(4)
        check = {"board": self.name, "listingRequests": 0}
        self.result = check
        try:
            client.check_policy(url)
            check["robotsAllowed"] = client.robots.can_fetch(
                url + "?" + urlencode(params), AGENT
            )
            check["access"] = (
                "method_not_confirmed" if check["robotsAllowed"] else "robots_denied"
            )
        except FetchError as e:
            check["access"] = e.state
            check["http"] = e.code
        raise StopTransport()


def check():
    for module, cls, name, host in [
        (linkedin, linkedin.LinkedIn, "LinkedIn", "www.linkedin.com"),
        (seek, seek.Seek, "JobStreet ID", "au.seek.com"),
    ]:
        gate = Gate(name, host)
        engine = cls()
        with patch.object(module, "create_session", return_value=gate):
            try:
                engine.scrape(
                    ScraperInput(
                        country_indeed=Country.INDONESIA,
                        search_term="actuarial",
                        location="Jakarta",
                        results_wanted=1,
                    )
                )
            except StopTransport:
                pass
        assert gate.result
        if module is seek:
            assert engine.market.domain == "id.jobstreet.com"
        print("JobSpy_CHECK", json.dumps(gate.result))


if __name__ == "__main__":
    check()
