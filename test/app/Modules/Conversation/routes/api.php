<?php

use App\Modules\Conversation\Http\Controllers\ConversationController;
use Illuminate\Support\Facades\Route;

Route::middleware('auth:sanctum')->group(function () {
    Route::get('/conversation/{id}/{type}', [ConversationController::class, 'getAllFromUserid']);
    Route::get('/conversations/getAll/{type}', [ConversationController::class, 'getAllConversations']);

    
    
    Route::post('/conversation/create', [ConversationController::class, 'Create']);
    Route::put('/conversations/{id}/name', [ConversationController::class, 'updateName']);
    Route::delete('/conversation/destroy/{id}', [ConversationController::class, 'destroy']);
});