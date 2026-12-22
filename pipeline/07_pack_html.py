"""Step 7: put the map data into the page template and write index.html."""
import project  # sets the working directory to the project root
page = open("web/template.html", encoding="utf-8").read()
meta = open("data/processed/meta.json", encoding="utf-8").read().replace("</", "<\\/")
page = page.replace("/*META*/0/*END*/", meta).replace("/*DATA*/", open("data/processed/data.b64").read())
open("index.html", "w", encoding="utf-8", newline="\n").write(page)
print("index.html", round(len(page) / 1e6, 1), "MB")
