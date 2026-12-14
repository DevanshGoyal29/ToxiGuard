import asyncio
import json
import pytest
from toxiguard import incident_ai as ai

def test_evidence_excludes_coordinates_and_truth():
    data = ai.evidence({"scenario":"calm","t":5,"soldiers":[{"id":1,"x":12,"truth":{},"link":"STALE"}],"alerts":[]})
    assert data["records"][0]["id"] == "node-1"
    assert data["records"][0]["link"] == "STALE"
    assert "x" not in data["records"][0]
    assert "truth" not in data["records"][0]

def test_missing_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        asyncio.run(ai.generate_report({"records":[]}))

@pytest.mark.parametrize("reference", ["node-1", "invented"])
def test_provider_response(monkeypatch, reference):
    monkeypatch.setenv("OPENAI_API_KEY", "test-only")
    class Client:
        def __init__(self, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass
        async def post(self, url, **kwargs):
            assert kwargs["headers"]["Authorization"] == "Bearer test-only"
            assert kwargs["json"]["response_format"]["type"] == "json_object"
            return self
        def raise_for_status(self): pass
        def json(self):
            return {"choices":[{"message":{"content":json.dumps({"summary":"Synthetic observation","findings":[{"observation":"Stale link","evidence_ids":[reference]}],"limitations":["Simulation only"]})}}]}
    monkeypatch.setattr(ai.httpx, "AsyncClient", Client)
    data = {"records":[{"id":"node-1","link":"STALE"}]}
    if reference == "invented":
        with pytest.raises(ValueError):
            asyncio.run(ai.generate_report(data))
    else:
        assert asyncio.run(ai.generate_report(data))["report"]["findings"][0]["evidence_ids"] == ["node-1"]
