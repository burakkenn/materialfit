"""FastAPI app for the MaterialFit UI."""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from materialfit.ansys_export import apdl_snippet, workbench_csv
from materialfit.elastic import auto_elastic_range
from materialfit.io import guess_columns, load_table, to_engineering
from materialfit.notes import InputError
from materialfit.pipeline import analyze, check_points

from . import settings as settings_mod
from . import store
from .serialize import analysis_json

REPO = Path(__file__).resolve().parent.parent
SAMPLE_PATH = REPO / "samples" / "ornek_celik.csv"
SAMPLE_DEFAULTS = {"A0": 78.5, "L0": 50}
FORCE_HINTS = ("kuvvet", "force", "(n)")


class SettingsBody(BaseModel):
    theme: Literal["light", "dark"]


class AnalyzeIn(BaseModel):
    file_id: str
    mode: Literal["stress_strain", "force_extension"]
    x_col: str
    y_col: str
    A0: float | None = None
    L0: float | None = None
    nu: float = 0.3
    z_pct: float | None = None
    alpha: float | None = None
    range: tuple[float, float] | None = None


class SpaStaticFiles(StaticFiles):
    """Serve the built front end; unknown non-API paths fall back to index.html."""

    async def get_response(self, path, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code == 404 and not path.startswith("api/"):
                return await super().get_response("index.html", scope)
            raise


def error_response(status: int, message: str, field: str) -> JSONResponse:
    return JSONResponse({"error": {"message": message, "field": field}}, status_code=status)


def describe(df, name: str, is_sample: bool) -> dict:
    cols = [str(c) for c in df.columns]
    xi, yi = guess_columns(cols)
    force = any(h in c.lower() for c in cols for h in FORCE_HINTS)
    return {
        "file_id": store.put(df, name, is_sample),
        "name": name,
        "rows": int(len(df)),
        "columns": cols,
        "guess": [xi, yi],
        "mode_guess": "force_extension" if force else "stress_strain",
        "is_sample": is_sample,
        "defaults": dict(SAMPLE_DEFAULTS) if is_sample else {"A0": None, "L0": None},
    }


def run_analysis(body: AnalyzeIn):
    entry = store.get(body.file_id)
    curve = to_engineering(entry.df, body.mode, body.x_col, body.y_col, A0=body.A0, L0=body.L0)
    check_points(curve)
    auto = auto_elastic_range(curve.strain, curve.stress)
    z = body.z_pct / 100 if body.z_pct is not None and body.z_pct > 0 else None
    a = analyze(curve, stress_range=body.range, nu=body.nu, reduction_area=z, alpha=body.alpha)
    return a, auto


def create_app(dist_dir: Path | None = None, settings_path: Path | None = None) -> FastAPI:
    app = FastAPI(title="MaterialFit")
    dist = Path(dist_dir) if dist_dir is not None else REPO / "web" / "dist"
    spath = Path(settings_path) if settings_path is not None else settings_mod.default_path()

    @app.exception_handler(InputError)
    async def _input_error(_: Request, exc: InputError):
        return error_response(422, str(exc), exc.field)

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError):
        loc = exc.errors()[0].get("loc", ())
        return error_response(422, "Geçersiz istek.", str(loc[-1]) if loc else "genel")

    @app.exception_handler(Exception)
    async def _unexpected(_: Request, exc: Exception):
        return error_response(500, f"Beklenmeyen hata: {exc}", "genel")

    @app.get("/api/health")
    def health():
        return {"ok": True}

    @app.get("/api/settings")
    def get_settings():
        return settings_mod.load(spath)

    @app.put("/api/settings")
    def put_settings(body: SettingsBody):
        data = {"theme": body.theme}
        settings_mod.save(spath, data)
        return data

    @app.post("/api/load")
    async def load(file: UploadFile = File(...)):
        name = file.filename or "dosya"
        df = load_table(await file.read(), name)
        return describe(df, name, False)

    @app.post("/api/analyze")
    def analyze_endpoint(body: AnalyzeIn):
        a, auto = run_analysis(body)
        return analysis_json(a, auto)

    @app.post("/api/export/csv")
    def export_csv(body: AnalyzeIn):
        a, _ = run_analysis(body)
        if len(a.table) == 0:
            return error_response(
                409, "Gevrek malzeme: plastisite tablosu yok, ANSYS'te sadece E ve ν gir.", "genel")
        return Response(workbench_csv(a.table), media_type="text/csv",
                        headers={"Content-Disposition": 'attachment; filename="materialfit_ansys.csv"'})

    @app.post("/api/export/apdl")
    def export_apdl(body: AnalyzeIn):
        a, _ = run_analysis(body)
        return {"text": apdl_snippet(a.elastic.E, a.nu, a.table)}

    @app.post("/api/sample")
    def sample():
        df = load_table(str(SAMPLE_PATH), SAMPLE_PATH.name)
        return describe(df, SAMPLE_PATH.name, True)

    if dist.exists():
        app.mount("/", SpaStaticFiles(directory=dist, html=True), name="static")
    return app


app = create_app()
