
# =========================================================
# INTERNALIGN AI - CAREER DIGITAL TWIN
# =========================================================

from collections import Counter

from modules.recommendation_engine import calculate_match


# =========================================================
# 1. BUILD CAREER DIGITAL TWIN
# =========================================================

def build_career_twin(student_skills, internships):

    student_skills = list(set(
        str(skill).strip()
        for skill in student_skills
        if str(skill).strip()
    ))

    total_match = 0
    internship_count = 0

    missing_skill_counts = Counter()
    matched_skill_counts = Counter()

    for internship in internships:

        required_skills = internship.get("skills", [])

        result = calculate_match(
            student_skills,
            required_skills
        )

        total_match += result["match_percentage"]
        internship_count += 1

        missing_skill_counts.update(
            result["missing_skills"]
        )

        matched_skill_counts.update(
            result["matched_skills"]
        )

    if internship_count > 0:
        readiness_score = round(
            total_match / internship_count,
            2
        )
    else:
        readiness_score = 0

    top_missing_skills = [
        skill
        for skill, count in missing_skill_counts.most_common(10)
    ]

    top_matched_skills = [
        skill
        for skill, count in matched_skill_counts.most_common(10)
    ]

    return {

        "current_skills": student_skills,

        "total_skills": len(student_skills),

        "readiness_score": readiness_score,

        "internships_analyzed": internship_count,

        "top_missing_skills": top_missing_skills,

        "top_matched_skills": top_matched_skills

    }
