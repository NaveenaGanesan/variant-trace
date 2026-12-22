import gzip
import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from variant_trace.sources.clinvar import extract, normalize


def xml(traits=None, measures=None):
    return f'''<ClinVarSet><RecordStatus>current</RecordStatus>
      <ReferenceClinVarAssertion>
        <ClinVarAccession Acc="RCV000000001" Version="2"/>
        <ClinicalSignificance DateLastEvaluated="2015-06-01">
          <Description>Uncertain significance</Description><ReviewStatus>single submitter</ReviewStatus>
        </ClinicalSignificance>
        <MeasureSet Type="Variant" ID="42">{measures or '<Measure Type="single nucleotide variant" ID="99"/>'}</MeasureSet>
        <TraitSet>{traits or '<Trait><Name><ElementValue Type="Preferred">Test disease</ElementValue></Name><XRef DB="MedGen" ID="C123"/></Trait>'}</TraitSet>
      </ReferenceClinVarAssertion>
      <ClinVarAssertion><RecordStatus>current</RecordStatus>
        <ClinVarAccession Acc="SCV000000001" Version="3"/>
        <ClinVarSubmissionID submitter="Test lab"/>
        <ClinicalSignificance><Description>Uncertain significance</Description><ReviewStatus>single submitter</ReviewStatus></ClinicalSignificance>
        <Citation><ID Source="PubMed">12345</ID></Citation>
        <Citation><ID Source="PubMed">12345.</ID></Citation>
      </ClinVarAssertion>
    </ClinVarSet>'''


class ArchiveTests(unittest.TestCase):
    def test_identifiers_and_citations_preserved(self):
        row, reason = normalize(ET.fromstring(xml()))
        self.assertEqual(reason, "accepted")
        self.assertEqual(row["variation_id"], "42")  # MeasureSet ID, not allele ID
        self.assertEqual(row["allele_id"], "99")
        self.assertEqual(row["condition_id"], "MedGen:C123")
        self.assertEqual(row["submissions"][0]["version"], "3")
        self.assertEqual(row["submissions"][0]["pmids"], ["12345"])
        self.assertEqual(row["invalid_pubmed_ids"], ["12345."])

    def test_ambiguous_conditions_and_haplotypes_excluded(self):
        trait = '<Trait><XRef DB="MedGen" ID="C123"/></Trait>'
        for content in (xml(traits=trait * 2), xml(measures='<Measure Type="deletion"/>')):
            self.assertIsNone(normalize(ET.fromstring(content))[0])

    def test_extract_retains_snapshot_date_and_verifiable_xml(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "release.xml.gz"
            with gzip.open(archive, "wt") as stream:
                stream.write('<ReleaseSet Dated="2016-01-04">' + xml() + '</ReleaseSet>')
            result = extract(archive, root / "out.jsonl", accessions={"RCV000000001"}, xml_directory=root / "xml")
            row = json.loads((root / "out.jsonl").read_text())
            self.assertEqual(result["counts"]["accepted"], 1)
            self.assertEqual(row["release_date"], "2016-01-04")
            self.assertTrue((root / "xml" / row["extracted_xml"]).exists())

    def test_duplicate_variant_condition_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "release.xml.gz"
            with gzip.open(archive, "wt") as stream:
                stream.write('<ReleaseSet Dated="2016-01-04">' + xml() * 2 + '</ReleaseSet>')
            with self.assertRaisesRegex(ValueError, "duplicate"):
                extract(archive, root / "out.jsonl")

    def test_missing_requested_record_preserves_previous_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, output = root / "release.xml.gz", root / "out.jsonl"
            output.write_text("previous valid output\n")
            with gzip.open(archive, "wt") as stream:
                stream.write('<ReleaseSet Dated="2016-01-04">' + xml() + '</ReleaseSet>')
            with self.assertRaisesRegex(ValueError, "not all requested"):
                extract(archive, output, accessions={"RCV000000002"})
            self.assertEqual(output.read_text(), "previous valid output\n")


if __name__ == "__main__":
    unittest.main()
