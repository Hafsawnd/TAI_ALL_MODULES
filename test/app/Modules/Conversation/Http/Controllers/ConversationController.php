<?php

namespace App\Modules\Conversation\Http\Controllers;

use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use App\Modules\Conversation\Models\Conversation;
use App\Modules\User\Models\User;



class ConversationController
{

    public function getAllConversations($type)
    {
        $auth = auth()->user();

        if ($auth->role !== "admin") {
            return response()->json([
                'status' => 403,
                'message' => 'Forbidden: Admin access required',
            ], 403);
        }

        if (!in_array($type, ['revenue', 'budget'])) {
            return response()->json([
                'status' => 400,
                'message' => 'Invalid conversation type',
            ], 400);
        }

        $conversations = Conversation::where('type', $type)
            ->latest()
            ->get();

        return response()->json($conversations);
    }


    public function getAllFromUserid($id, $type)
    {
        $auth = auth()->user();
        $user = User::findOrFail($id);


        if (!($auth->role === "admin" || $auth->id_user === $user->id_user)) {
            return response()->json([
                'status' => 403,
                'message' => 'Unauthorized ',
            ]);
        }
        if (!in_array($type, ['revenue', 'budget'])) {
            return response()->json([
                'status' => 400,
                'message' => 'Invalid conversation type',
            ], 400);
        }
        $conversations = $user->conversations()->where('type', $type)
            ->latest()
            ->get();

        return response()->json($conversations);
    }

    /**
     * Display the module welcome screen
     *
     * @return \Illuminate\Http\Response
     */
    public function create(Request $request): JsonResponse
    {
        $conversation = Conversation::create([
            'name' => $request->name,
            'id_user' => $request->id_user,
            'type' => $request->type,
        ]);

        return response()->json([
            'status' => 200,
            'message' => 'Coversation created successfully',
            'conversation' => $conversation,
        ], 200);
    }

    public function updateName(Request $request, $id)
    {
        $conv = Conversation::findOrFail($id);
        $conv->update(['name' => $request->name]);
        return response()->json([
            'status' => 200,
            'message' => 'Coversation updated successfully',
            'conversation' => $conv,
        ], 200);
    }

    public function destroy($id)
    {
        $user = auth()->user();
        if ((!$user->role === "admin")) {
            return response()->json([
                'status' => 403,
                'message' => 'Forbidden: Admin access required',
            ], 403);
        }
        $conversation = Conversation::query()->where('id_conv', $id)->first();

        if (!$conversation) {
            return response()->json(['message' => 'Conversation not found or unauthorized'], 404);
        }
        $conversation->messages()->delete();
        $conversation->delete();

        return response()->json(['message' => 'Conversation and messages deleted successfully']);
    }
}
