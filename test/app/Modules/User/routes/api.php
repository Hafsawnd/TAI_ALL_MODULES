<?php

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;
use App\Modules\User\Http\Controllers\UserController;


Route::middleware('auth:sanctum')->post('/users/create', [UserController::class, 'create']); //with auth
//Route::post('/users/create', [UserController::class, 'create']); // no auth

Route::middleware('auth:sanctum')->put('/users/update', [UserController::class, 'update']);


Route::middleware('auth:sanctum')->get('/users', [UserController::class, 'index']);
Route::post('/users/login', [UserController::class, 'login']);
Route::middleware('auth:sanctum')->post('/users/logout', [UserController::class, 'logout']);

Route::middleware('auth:sanctum')->put('/users/setRole', [UserController::class, 'SetRole']);

Route::middleware('auth:sanctum')->put('/users/{id}', [UserController::class, 'updateById']);
Route::middleware('auth:sanctum')->delete('/users/{id}', [UserController::class, 'destroy']);