<?php
Route::middleware('auth:sanctum')->delete('conversation/destroy/{id}', [ConversationController:: class, 'destroy'])->middleware('auth:sanctum');