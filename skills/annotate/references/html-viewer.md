# HTML viewer

Step 9 of `annotate`, only when someone asks for it.

```
python3 -I skills/annotate/scripts/spec_md.py html <folder> --img <shots dir>
```

- Writes a self-contained `design-spec.html` next to `spec/`, no JavaScript (mail filters accept it). Images use paths relative to the HTML file: send the HTML with the shots folder. Without `--img`, screen cells show the route.
- The page chrome uses its own `--kit-*` variables (light and dark); the DS bundle is embedded in a low-priority layer.
- Never edit the HTML: fix the Markdown or JSON and generate again.
- Check in a browser at 1280 and 400 px: no broken image, no horizontal scroll, no console error, pin numbers match the pin tables.
