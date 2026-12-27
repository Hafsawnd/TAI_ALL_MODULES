<?php

use App\Modules\Message\Http\Controllers\MessageController;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;


Route::middleware('auth:sanctum')->post('/message/create', [MessageController::class, 'Create']);
Route::middleware('auth:sanctum')->get('/messages/{id}', [MessageController::class, 'getMessages'])->middleware('auth:sanctum');