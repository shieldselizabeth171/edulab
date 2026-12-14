#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
app.py — FastAPI 后端服务入口。
"""

from __future__ import annotations

from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .generator import generate_problem, list_metadata

app = FastAPI(
    title="立体几何随机出题与试卷配图 API",
    version="0.1.0",
    description="基于 wy51ai/edulab SymPy 确定性几何内核的立体几何题目与 SVG 数据服务。",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/meta")
def get_meta():
    return list_metadata()


@app.get("/api/problem/random")
def get_random_problem(
    solid: str = Query(default="all", description="几何体 ID 或 all"),
    qtype: str = Query(default="all", description="题型 ID 或 all"),
    seed: Optional[int] = Query(default=None, description="可选随机种子"),
):
    try:
        return generate_problem(solid=solid, qtype=qtype, seed=seed)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
