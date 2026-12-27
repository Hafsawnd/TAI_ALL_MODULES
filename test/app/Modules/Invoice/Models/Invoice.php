<?php

namespace App\Modules\Invoice\Models;

use Illuminate\Database\Eloquent\Model;

class Invoice extends Model
{
    protected $primaryKey = 'id_invoice';
    protected $fillable = [
        'id_user',
        'supplier_name',
        'numero_invoice',
        'ICE',
        'amount',
        'designation',
        'file_name',
        'currency',
        'status',
        'date_invoice',
        'path'
    ];

}
