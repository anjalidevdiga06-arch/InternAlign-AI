from datetime import datetime, timedelta, timezone
import unittest

import pandas as pd
import requests

from modules.internship_sources import (
    ADZUNA_SEARCH_TERMS,
    ADZUNA_PAGE_NUMBERS,
    INTERNSHIP_COLUMNS,
    MAX_LISTING_AGE_DAYS,
    adzuna_job_to_record,
    combine_internship_sources,
    filter_internships_by_core_fields,
    fetch_adzuna_internships,
    fetch_greenhouse_internships,
    fetch_lever_internships,
    fetch_jobicy_internships,
    filter_recent_internships,
    hide_unavailable_columns,
)
from modules.recommendation_engine import rank_internships


class FakeResponse:
    def raise_for_status(self):
        return None

    def json(self):
        return {
            "results": [
                {
                    "title": "Data Analyst Internship",
                    "description": (
                        "Perform data analysis with Python and SQL. Hybrid work. "
                        "Monthly stipend: INR 20,000."
                    ),
                    "company": {"display_name": "Example Co"},
                    "location": {"display_name": "Bengaluru"},
                    "redirect_url": "https://example.com/apply",
                    "created": (
                        datetime.now(timezone.utc) - timedelta(days=2)
                    ).isoformat(),
                    "category": {
                        "label": "Data Science & Analytics",
                        "tag": "data-science",
                    },
                    "salary_min": 240000,
                    "salary_max": 360000,
                    "salary_is_predicted": "0",
                },
                {
                    "title": "Junior Developer",
                    "description": "Full-time role",
                },
            ]
        }


class FakeJobicyResponse:
    def raise_for_status(self):
        return None

    def json(self):
        return {
            "jobs": [
                {
                    "jobTitle": "Data Analyst Intern",
                    "jobDescription": "Perform data analysis with Python and SQL",
                    "companyName": "Jobicy Co",
                    "jobIndustry": ["Data Science & Analytics"],
                    "jobType": ["Internship"],
                    "jobGeo": "APAC",
                    "url": "https://jobicy.com/jobs/123",
                    "pubDate": (
                        datetime.now(timezone.utc) - timedelta(days=2)
                    ).isoformat(),
                },
                {
                    "jobTitle": "Full-time Analyst",
                    "jobDescription": "Analyze data",
                    "companyName": "Jobicy Co",
                    "jobType": ["Full-Time"],
                },
            ]
        }


class FakeGreenhouseResponse:
    def raise_for_status(self):
        return None

    def json(self):
        recent_date = (
            datetime.now(timezone.utc) - timedelta(days=2)
        ).isoformat()
        return {
            "jobs": [
                {
                    "title": "Data Analyst Intern",
                    "company_name": "Groww",
                    "location": {"name": "Bengaluru, India"},
                    "content": "Python and SQL analytics internship.",
                    "absolute_url": "https://boards.greenhouse.io/groww/jobs/1",
                    "first_published": recent_date,
                    "application_deadline": "2026-12-30T23:59:00Z",
                },
                {
                    "title": "Data Analyst Intern",
                    "company_name": "Groww",
                    "location": {"name": "New York, USA"},
                    "content": "Python and SQL analytics internship.",
                    "absolute_url": "https://boards.greenhouse.io/groww/jobs/2",
                    "first_published": recent_date,
                },
                {
                    "title": "Data Analyst",
                    "company_name": "Groww",
                    "location": {"name": "Bengaluru, India"},
                    "content": "Full-time Python role.",
                    "absolute_url": "https://boards.greenhouse.io/groww/jobs/3",
                    "first_published": recent_date,
                },
                {
                    "title": "Recruitment Trainee",
                    "company_name": "Groww",
                    "location": {"name": "Bengaluru, India"},
                    "content": "Full-time recruitment training role.",
                    "absolute_url": "https://boards.greenhouse.io/groww/jobs/4",
                    "first_published": recent_date,
                },
            ]
        }


class FakeLeverResponse:
    def raise_for_status(self):
        return None

    def json(self):
        created_at = int(
            (datetime.now(timezone.utc) - timedelta(days=2)).timestamp()
            * 1000
        )
        return [
            {
                "text": "Software Engineer Intern",
                "country": "India",
                "categories": {
                    "location": "Bengaluru, Karnataka",
                    "allLocations": ["Bengaluru, Karnataka"],
                },
                "descriptionPlain": "Python and backend development.",
                "createdAt": created_at,
                "hostedUrl": "https://jobs.lever.co/meesho/example",
                "workplaceType": "hybrid",
            },
            {
                "text": "Software Engineer Intern",
                "country": "United States",
                "categories": {"location": "San Francisco, CA"},
                "descriptionPlain": "Python and backend development.",
                "createdAt": created_at,
                "hostedUrl": "https://jobs.lever.co/meesho/other",
            },
        ]


class InternshipSourcesTests(unittest.TestCase):
    def test_fetches_multiple_searches_and_keeps_internships_only(self):
        searches = []
        pages = []

        def fake_get(url, *, params, timeout):
            searches.append(params["what"])
            pages.append(url.rsplit("/", 1)[-1])
            self.assertEqual(params["sort_by"], "date")
            self.assertEqual(params["max_days_old"], MAX_LISTING_AGE_DAYS)
            return FakeResponse()

        records, errors = fetch_adzuna_internships(
            "test-id",
            "test-key",
            request_get=fake_get,
        )

        expected_searches = [
            term
            for term in ADZUNA_SEARCH_TERMS
            for _ in ADZUNA_PAGE_NUMBERS
        ]
        self.assertEqual(searches, expected_searches)
        self.assertEqual(
            pages,
            [str(page) for _ in ADZUNA_SEARCH_TERMS for page in ADZUNA_PAGE_NUMBERS],
        )
        self.assertEqual(
            len(records),
            len(ADZUNA_SEARCH_TERMS) * len(ADZUNA_PAGE_NUMBERS),
        )
        self.assertEqual(errors, [])
        self.assertEqual(records[0]["Source"], "Adzuna")
        self.assertEqual(records[0]["Skills"], "Python, SQL, Data Analysis")
        self.assertEqual(records[0]["Skills Basis"], "From listing description")
        self.assertEqual(records[0]["Domain"], "Data Science")
        self.assertEqual(records[0]["Experience Level"], "Internship")
        self.assertEqual(records[0]["Eligible Degree"], "Not provided by source")
        self.assertEqual(records[0]["Eligible Year"], "Not provided by source")
        self.assertEqual(records[0]["Work Mode"], "Hybrid")
        self.assertEqual(records[0]["Stipend"], "₹20,000/month")
        self.assertEqual(records[0]["Monthly Stipend (INR)"], 20000)
        self.assertEqual(records[0]["Application Deadline"], "Not provided")
        self.assertEqual(
            records[0]["Salary Range"],
            "₹240,000 - 360,000 (period not stated)",
        )

    def test_combines_sources_and_deduplicates_live_results(self):
        live_records = [
            {
                "Company": "Example Co",
                "Role": "Python Internship",
                "Location": "Bengaluru",
                "Apply URL": "https://example.com/apply",
                "Source": "Adzuna",
            },
            {
                "Company": "Example Co",
                "Role": "Python Internship",
                "Location": "Bengaluru",
                "Apply URL": "https://example.com/apply",
                "Source": "Adzuna",
            },
            {
                "Company": "Jobicy Co",
                "Role": "Data Analyst Intern",
                "Location": "APAC",
                "Apply URL": "https://jobicy.com/jobs/123",
                "Source": "Jobicy",
            },
        ]

        combined = combine_internship_sources(live_records)

        self.assertEqual(len(combined), 2)
        self.assertEqual(combined.iloc[0]["Source"], "Adzuna")
        self.assertEqual(combined.iloc[1]["Source"], "Jobicy")
        self.assertEqual(combined.iloc[0]["Apply URL"], "https://example.com/apply")

    def test_empty_live_results_keep_the_listing_schema(self):
        combined = combine_internship_sources([])
        filtered = filter_internships_by_core_fields(combined)

        self.assertTrue(combined.empty)
        self.assertTrue(filtered.empty)
        self.assertEqual(tuple(combined.columns), INTERNSHIP_COLUMNS)
        self.assertEqual(tuple(filtered.columns), INTERNSHIP_COLUMNS)

    def test_recent_filter_excludes_stale_missing_and_future_dates(self):
        now = pd.Timestamp("2026-12-18T00:00:00Z")
        listings = pd.DataFrame(
            [
                {"Role": "Recent", "Posted Date": "2026-12-10"},
                {"Role": "At age limit", "Posted Date": "2026-11-18"},
                {"Role": "Stale", "Posted Date": "2025-12-10"},
                {"Role": "Unknown date", "Posted Date": ""},
                {"Role": "Future date", "Posted Date": "2026-12-20"},
            ],
            columns=INTERNSHIP_COLUMNS,
        )

        recent = filter_recent_internships(listings, now=now)

        self.assertEqual(
            recent["Role"].tolist(),
            ["Recent", "At age limit"],
        )

    def test_hides_unavailable_columns_and_fills_missing_cells(self):
        listings = pd.DataFrame({
            "Role": ["Data Analyst Intern", "Marketing Intern"],
            "Salary Range": ["Not disclosed", "Not disclosed"],
            "Eligible Degree": ["B.Tech", "Not provided by source"],
            "Monthly Stipend (INR)": [None, 5000],
        })

        display_data = hide_unavailable_columns(listings)

        self.assertNotIn("Salary Range", display_data.columns)
        self.assertIn("Eligible Degree", display_data.columns)
        self.assertEqual(
            display_data.loc[1, "Eligible Degree"],
            "Not provided by source",
        )
        self.assertEqual(
            display_data.loc[0, "Monthly Stipend (INR)"],
            "Not disclosed",
        )
        self.assertFalse(display_data.isin([""]).any().any())

    def test_core_filter_requires_stipend_and_populated_listing_details(self):
        complete = {
            "Company": "Example Co",
            "Role": "Data Analyst Intern",
            "Skills": "Python, SQL",
            "Skills Basis": "From listing description",
            "Domain": "Data Science",
            "Work Mode": "Any",
            "Stipend": "₹15,000/month",
            "Monthly Stipend (INR)": 15000,
            "Experience Level": "Internship",
            "Location": "Bengaluru, India",
            "Apply URL": "https://example.com/apply",
        }
        missing_stipend = {
            **complete,
            "Role": "No stipend",
            "Stipend": "Not disclosed",
            "Monthly Stipend (INR)": None,
        }
        inferred_skills = {
            **complete,
            "Role": "Inferred skills",
            "Skills Basis": "Inferred from role title",
        }
        source_stipend_without_monthly_inr = {
            **complete,
            "Role": "Hourly paid internship",
            "Stipend": "$500/week",
            "Monthly Stipend (INR)": None,
        }
        duration_without_stipend_amount = {
            **complete,
            "Role": "Duration is not a stipend",
            "Stipend": "Stipend for 3 months",
            "Monthly Stipend (INR)": None,
        }
        missing_apply_url = {
            **complete,
            "Role": "No application URL",
            "Apply URL": "",
        }

        filtered = filter_internships_by_core_fields(
            pd.DataFrame(
                [
                    complete,
                    missing_stipend,
                    inferred_skills,
                    source_stipend_without_monthly_inr,
                    duration_without_stipend_amount,
                    missing_apply_url,
                ],
                columns=INTERNSHIP_COLUMNS,
            )
        )

        self.assertEqual(
            filtered["Role"].tolist(),
            [
                "Data Analyst Intern",
                "Inferred skills",
                "Hourly paid internship",
            ],
        )
        self.assertEqual(filtered.iloc[0]["Work Mode"], "Any")

    def test_fetches_current_india_internships_from_greenhouse(self):
        requests_made = []

        def fake_get(url, *, params, timeout):
            requests_made.append((url, params))
            return FakeGreenhouseResponse()

        records, errors = fetch_greenhouse_internships(
            request_get=fake_get,
            boards=(("Groww", "groww"),),
        )

        self.assertEqual(len(requests_made), 1)
        self.assertEqual(requests_made[0][1], {"content": "true"})
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["Role"], "Data Analyst Intern")
        self.assertEqual(records[0]["Source"], "Greenhouse (Groww)")
        self.assertEqual(records[0]["Application Deadline"], "2026-12-30T23:59:00Z")
        self.assertEqual(errors, [])

    def test_fetches_current_india_internships_from_lever(self):
        records, errors = fetch_lever_internships(
            request_get=lambda url, *, params, timeout: FakeLeverResponse(),
            sites=(("Meesho", "meesho"),),
        )

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["Role"], "Software Engineer Intern")
        self.assertEqual(records[0]["Source"], "Lever (Meesho)")
        self.assertEqual(records[0]["Work Mode"], "Hybrid")
        self.assertTrue(records[0]["Posted Date"])
        self.assertEqual(errors, [])

    def test_fetches_internship_records_from_jobicy(self):
        requests_made = []

        def fake_get(url, *, params, headers, timeout):
            requests_made.append((url, params))
            return FakeJobicyResponse()

        records, errors = fetch_jobicy_internships(request_get=fake_get)

        self.assertEqual(len(requests_made), 1)
        self.assertEqual(requests_made[0][1]["type"], "internship")
        self.assertEqual(requests_made[0][1]["geo"], "apac")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["Source"], "Jobicy")
        self.assertEqual(records[0]["Apply URL"], "https://jobicy.com/jobs/123")
        self.assertEqual(records[0]["Skills"], "Python, SQL, Data Analysis")
        self.assertEqual(records[0]["Domain"], "Data Science")
        self.assertEqual(records[0]["Work Mode"], "Remote")
        self.assertEqual(records[0]["Stipend"], "Not disclosed")
        self.assertIsNone(records[0]["Monthly Stipend (INR)"])
        self.assertEqual(errors, [])

    def test_adzuna_without_work_mode_or_stipend_does_not_invent_values(self):
        record = adzuna_job_to_record({
            "title": "Compliance Engineer Intern",
            "description": "Support legal compliance operations.",
            "company": {"display_name": "Example Co"},
            "location": {"display_name": "Bengaluru, India"},
            "category": {"label": "Legal & Compliance"},
        })

        self.assertEqual(record["Domain"], "Legal & Compliance")
        self.assertEqual(record["Work Mode"], "Any")
        self.assertEqual(record["Experience Level"], "Internship")
        self.assertEqual(record["Stipend"], "Not disclosed")
        self.assertIsNone(record["Monthly Stipend (INR)"])

    def test_reads_structured_work_mode_fields(self):
        examples = (
            ("workplaceType", "hybrid", "Hybrid"),
            ("jobLocationType", "office-based", "On-site"),
            ("work_mode", "work-from-home", "Remote"),
            ("remote", True, "Remote"),
        )
        for field, value, expected_mode in examples:
            with self.subTest(field=field, value=value):
                record = adzuna_job_to_record({
                    "title": "Software Engineer Intern",
                    "description": "Build software with the team.",
                    field: value,
                })

                self.assertEqual(record["Work Mode"], expected_mode)

    def test_reads_explicit_work_mode_from_adzuna_location(self):
        record = adzuna_job_to_record({
            "title": "Customer Support Intern",
            "description": "Support customers and the operations team.",
            "location": {"display_name": "Remote - India"},
        })

        self.assertEqual(record["Work Mode"], "Remote")

    def test_extracts_degree_and_graduation_batch_when_stated(self):
        record = adzuna_job_to_record({
            "title": "Software Engineer Intern",
            "description": (
                "Open to B.Tech or B.E. candidates graduating in 2027."
            ),
            "company": {"display_name": "Example Co"},
        })

        self.assertEqual(record["Experience Level"], "Internship")
        self.assertEqual(record["Eligible Degree"], "B.Tech, B.E.")
        self.assertEqual(record["Eligible Year"], "2027")

    def test_infers_role_skill_when_the_source_description_omits_it(self):
        record = adzuna_job_to_record({
            "title": "Data Analyst Intern",
            "description": "Support the analytics team.",
            "company": {"display_name": "Example Co"},
        })

        self.assertEqual(record["Skills"], "Data Analysis")
        self.assertEqual(record["Skills Basis"], "Inferred from role title")

    def test_jobicy_failure_is_reported_without_discarding_other_providers(self):
        def failed_get(url, *, params, headers, timeout):
            raise requests.Timeout("offline")

        records, errors = fetch_jobicy_internships(request_get=failed_get)

        self.assertEqual(records, [])
        self.assertEqual(errors, ["Jobicy"])

    def test_partial_source_failure_keeps_successful_results(self):
        def fake_get(url, *, params, timeout):
            if params["what"] == "intern":
                raise requests.ConnectionError("offline")
            return FakeResponse()

        records, errors = fetch_adzuna_internships(
            "test-id",
            "test-key",
            request_get=fake_get,
        )

        self.assertIn("intern", errors)
        self.assertEqual(
            len(records),
            (len(ADZUNA_SEARCH_TERMS) - 1) * len(ADZUNA_PAGE_NUMBERS),
        )

    def test_recommendations_keep_listing_source_and_apply_details(self):
        recommendation = rank_internships(
            ["Python"],
            [{
                "title": "Python Internship",
                "company": "Example Co",
                "skills": ["Python"],
                "domain": "AI/ML",
                "work_mode": "Remote",
                "location": "Bengaluru",
                "apply_url": "https://example.com/apply",
                "source": "Adzuna",
            }],
            ["AI/ML"],
            "Remote",
            "Any",
            "Any",
            "Beginner",
        )[0]

        self.assertEqual(recommendation["location"], "Bengaluru")
        self.assertEqual(recommendation["apply_url"], "https://example.com/apply")
        self.assertEqual(recommendation["source"], "Adzuna")

    def test_unspecified_work_mode_matches_any_preference(self):
        recommendation = rank_internships(
            ["Python"],
            [{
                "title": "Python Internship",
                "company": "Example Co",
                "skills": ["Python"],
                "domain": "AI/ML",
                "work_mode": "Any",
                "location": "Bengaluru",
            }],
            ["AI/ML"],
            "Remote",
            "Any",
            "Any",
            "Beginner",
        )[0]

        self.assertEqual(recommendation["work_mode_match"], 100)


if __name__ == "__main__":
    unittest.main()
