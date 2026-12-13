from ctxpack.analyzers.dependency_graph import build_dependency_graph
from ctxpack.core.relevance import _file_type_score, score_files
from ctxpack.core.scanner import scan_project
from ctxpack.languages import language_for_path


def test_scanner_includes_dart_and_common_languages(tmp_path):
    paths = ["lib/main.dart", "src/main.py", "src/App.java",
             "src/Program.cs", "src/index.ts", "src/index.jsx"]
    for name in paths:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("// sample", encoding="utf-8")
    found = {item.path for item in scan_project(tmp_path)}
    assert set(paths).issubset(found)

def test_dart_is_classified_as_source_code():
    from pathlib import Path
    assert language_for_path(Path("lib/main.dart")) == "dart"
    assert _file_type_score(Path("lib/main.dart")) == 100.0

def test_dart_local_import_edges(tmp_path):
    (tmp_path / "lib" / "services").mkdir(parents=True)
    (tmp_path / "lib" / "main.dart").write_text(
        "import 'services/diagnosis_service.dart';\\nvoid main() {}",
        encoding="utf-8")
    (tmp_path / "lib" / "services" / "diagnosis_service.dart").write_text(
        "class DiagnosisService {}",
        encoding="utf-8")
    graph = build_dependency_graph(tmp_path)
    assert ("lib/main.dart", "lib/services/diagnosis_service.dart") in graph.edges

def test_dart_package_import_maps_to_lib(tmp_path):
    (tmp_path / "lib" / "services").mkdir(parents=True)
    (tmp_path / "lib" / "main.dart").write_text(
        "import 'package:sample_app/services/diagnosis.dart';",
        encoding="utf-8")
    (tmp_path / "lib" / "services" / "diagnosis.dart").write_text(
        "class Diagnosis {}",
        encoding="utf-8")
    graph = build_dependency_graph(tmp_path)
    assert ("lib/main.dart", "lib/services/diagnosis.dart") in graph.edges

def test_typescript_relative_import_edge(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.ts").write_text(
        "import { helper } from './helper';", encoding="utf-8")
    (tmp_path / "src" / "helper.ts").write_text(
        "export const helper = 1;", encoding="utf-8")
    graph = build_dependency_graph(tmp_path)
    assert ("src/main.ts", "src/helper.ts") in graph.edges

def test_scanner_excludes_dotnet_and_flutter_generated_dirs(tmp_path):
    for folder, filename in [(".dart_tool", "generated.dart"),
                             ("obj", "Generated.cs"),
                             ("target", "Generated.java")]:
        path = tmp_path / folder
        path.mkdir()
        (path / filename).write_text("generated", encoding="utf-8")
    assert scan_project(tmp_path) == []

def test_scanner_does_not_blanket_exclude_public_firebase_config(tmp_path):
    target = tmp_path / "google-services.json"
    target.write_text('{"project_info": {}}', encoding="utf-8")
    assert [item.path for item in scan_project(tmp_path)] == ["google-services.json"]

def test_task_ranking_favors_dart_diagnosis_file(tmp_path):
    (tmp_path / "lib" / "services").mkdir(parents=True)
    (tmp_path / "lib" / "services" / "ai_diagnosis_service.dart").write_text(
        "class AiDiagnosisService { void diagnoseVehicle() {} }",
        encoding="utf-8")
    (tmp_path / "README.md").write_text("A general app.", encoding="utf-8")
    files = scan_project(tmp_path)
    graph = build_dependency_graph(tmp_path)
    ranked = score_files(tmp_path, files, "improve AI vehicle diagnosis service", graph)
    assert ranked[0].path == "lib/services/ai_diagnosis_service.dart"
