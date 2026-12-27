<?php

namespace App\Modules\Conversation\Models;

use App\Modules\Message\Models\Message;
use Illuminate\Database\Eloquent\Model;

class Conversation extends Model
{
    protected $primaryKey = 'id_conv';
    protected $fillable = [
        'id_conv',
        'id_user',
        'name',
        'type'
    ];

    public function scopeRevenue($query)
    {
        return $query->where('type', 'revenue');
    }

    public function scopeBudget($query)
    {
        return $query->where('type', 'budget');
    }

    public function messages()
    {
        return $this->hasMany(Message::class, 'id_conv', 'id_conv');
    }
}
