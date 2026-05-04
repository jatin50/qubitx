def generate_roadmap(missing_skills):

    roadmap = {}

    for skill in missing_skills:
        nice = skill.title()

        roadmap[nice] = [
            f"Learn {nice} fundamentals",
            f"Build a project using {nice}",
            f"Add {nice} to your resume",
        ]

    return roadmap
