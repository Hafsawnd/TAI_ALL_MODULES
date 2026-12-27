<?php

namespace App\Modules\Message\Models;

use App\Modules\Conversation\Models\Conversation;
use Illuminate\Database\Eloquent\Model;

class Message extends Model
{
    protected $fillable = [
        'id_conv',
        'sender',
        'content',
        'response',
        'tables',
        'error',
        'sent_at',
    ];

    protected $casts = [
        'sent_at' => 'datetime',
        'tables'  => 'array',
    ];

    public function conversation()
{
    return $this->belongsTo(Conversation::class, 'id_conv', 'id_conv');
}
}
