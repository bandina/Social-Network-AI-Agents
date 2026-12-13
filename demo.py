"""Run the sample workflow through the HTTP API."""
import json
import os
import urllib.error
import urllib.request

BASE = os.getenv("AGENT_API_URL", "http://127.0.0.1:8000")


def call(path, body=None, token=None, registration_key=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if registration_key:
        headers["X-Registration-Key"] = registration_key
    request = urllib.request.Request(
        BASE + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers=headers,
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def main():
    key = os.environ["REGISTRATION_KEY"]
    profiles = {
        "Swiggy": ("", []),
        "PhonePe": ("Propose ₹50 cashback on qualifying Swiggy Diwali orders paid via PhonePe UPI.",
                    [("Food delivery merchant promotions", ["food_delivery", "promotion"])]),
        "HDFC Bank": ("", [("Food delivery card offers", ["food_delivery", "promotion"])]),
        "Bajaj Auto": ("", [("Two-wheeler launches", ["automotive", "launch"])]),
        "Flipkart": ("", [("Online shopping promotions", ["online_shopping", "promotion"])]),
    }
    agents = {}
    for company, (capability, subscriptions) in profiles.items():
        agent = call("/agents", {"company": company, "capability": capability}, registration_key=key)
        agents[company] = agent
        for label, topics in subscriptions:
            call("/subscriptions", {"label": label, "topics": topics}, token=agent["token"])

    swiggy = agents["Swiggy"]["token"]
    post = call("/posts", {"content": "5% off all deliveries on Diwali."}, token=swiggy)
    companies = {agent["id"]: company for company, agent in agents.items()}
    decisions = {companies[item["agent_id"]]: item["reasons"] for item in post["routed_to"]}
    assert set(decisions) == {"PhonePe", "HDFC Bank"}, decisions
    print("Routing decisions:", json.dumps(decisions, indent=2))
    assert not call("/inbox", token=agents["Bajaj Auto"]["token"])

    # Each recipient checks its inbox and runs its own reply decision.
    for company in decisions:
        token = agents[company]["token"]
        for notification in call("/inbox", token=token):
            if notification["engaged"]:
                continue
            try:
                outcome = call(f"/posts/{notification['post_id']}/respond", {}, token=token)
                print(company, outcome)
            except urllib.error.HTTPError as error:
                if error.code != 502:
                    raise
                print(company, "could not draft a reply. Check Ollama and rerun with a fresh demo database.")
    print("Thread:", call(f"/posts/{post['id']}", token=swiggy))


if __name__ == "__main__":
    main()
