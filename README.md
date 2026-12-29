# PKUAFT skills

Agent skills for everyday use.

## skills

| Skill | What it does |
| --- | --- |
| [phbs-classroom-booking](skills/phbs-classroom-booking/SKILL.md) | PHBS club classroom booking: pick the branch, build a fact sheet, prepare the application form and event plan, write copy-ready mail |
| [pkusz-activity-reporting](skills/pkusz-activity-reporting/SKILL.md) | Prepare activity reports for student clubs at Peking University Shenzhen Graduate School (PKUSZ), verify attendance and photos, share approved files, and track submissions and receipts. |

## install

```bash
npx skills add https://github.com/PKUAFT/skills -s phbs-classroom-booking -y
npx skills add https://github.com/PKUAFT/skills -s pkusz-activity-reporting -y
```

`-s` picks one skill and `-y` skips the prompts; drop `-s` to install every skill in this repository. Update what is already installed:

```bash
npx skills update -y
```

## add a skill

Create a directory under `skills/` and write its `SKILL.md` with `name` and `description` in the frontmatter; split the rest into `rules/`, `reference/` or `assets/` only when a file earns its keep.
