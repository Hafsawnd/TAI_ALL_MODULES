<?php

use App\Modules\Invoice\Http\Controllers\InvoiceController;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;



//Route::middleware('auth:sanctum')->post('/invoices/upload', [InvoiceController::class, 'upload']);

Route::middleware('auth:sanctum')->group(function () {
    Route::get('invoices/index/{id_user}', [InvoiceController::class, 'index']);
    Route::post('invoices/upload', [InvoiceController::class, 'upload']);
    Route::put('invoices/{id}', [InvoiceController::class, 'update']);
    Route::delete('invoices/del/{id}', [InvoiceController::class, 'destroy']);
});
