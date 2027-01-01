# Put the app online

You need a laptop for about 20 minutes. No coding.

## 1. Upload to GitHub

1. Unzip the project on your laptop. Keep the original zip as a backup.
2. Sign in to github.com, or make a free account.
3. Press **+**, then **New repository**. Name it `aaj-ka-khana`, choose **Public**, press **Create repository**.
4. Press **uploading an existing file**.
5. Open the `mealplanner` folder, select everything inside it, and drag it into the page.
6. Press **Commit changes**. Check that you can see `server.py`, `render.yaml` and the `data`, `evals`, `planner`, `tests` and `web` folders.

## 2. Publish on Render

1. Go to render.com and sign in with GitHub.
2. Press **New**, then **Blueprint**, and choose your repository. Render reads the settings from `render.yaml`.
3. If it asks for `ANTHROPIC_API_KEY`, leave it empty for now.
4. Wait a few minutes. You now have a link to share.

On the free plan, the app sleeps after 15 minutes without visitors, and waking up takes about a minute. Open it once before an interview.

## 3. Turn on AI answers (optional, costs a little)

1. Make an API key at platform.claude.com. Add a small credit and set a low monthly spend limit first.
2. In Render, open your app's **Environment** page and add `ANTHROPIC_API_KEY` with your key.
3. Never put the key in GitHub, in a chat or in a screenshot. Anyone with the key can spend your credit.

## 4. Check it yourself

- Make a plan for yourself. Would you really eat it?
- Tick the peanut allergy. No dish should have peanuts.
- Set the target weight to 40 kg for a height of 160 cm. It must refuse.
- Ask: "what can I eat instead of the dinner dishes?"
- Open it on your phone.
