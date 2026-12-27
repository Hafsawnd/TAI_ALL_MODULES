<?php
namespace App\Modules\User\Http\Controllers;
use App\Http\Controllers\Controller;
use App\Modules\User\Models\User;
use GuzzleHttp\Psr7\Response;
use Illuminate\Http\Request;
use Illuminate\Http\JsonResponse;
use Illuminate\Support\Facades\Auth;
use Illuminate\Validation\ValidationException;

class UserController extends Controller
{

    public function index()
    {
        $auth = Auth::user();
        if ($auth->role != "admin") {
            return response()->json([
                'status' => 401,
                'message' => 'Unauthorized ',
            ]);
        }
        return response()->json(User::all());
    }


    public function login(Request $request)
    {
        $credentials = $request->validate([
            'email' => ['required', 'email'],
            'password' => ['required'],
        ]);

        if (Auth::attempt($credentials)) {
            $token = Auth::user()->createToken('auth_token')->plainTextToken;

            return response()->json([
                'message' => 'Login successful',
                'user' => Auth::user(),
                'access_token' => $token,
                'token_type' => 'Bearer',
            ], 200);
        }

        throw ValidationException::withMessages([
            'email' => ['The provided credentials do not match our records.'],
        ]);
    }

    public function logout(Request $request)
    {
        //Auth::user()->tokens()->delete();
        auth()->user()->tokens()->delete();
        //$request->session()->invalidate();
        //$request->session()->regenerateToken();

        return response()->json(['message' => 'Logged out successfully']);
    }
    /**
     * Display the module welcome screen
     *
     * @return \Illuminate\Http\Response
     */
    public function create(Request $request): JsonResponse
    {
        $user = new User();

        $user->username = $request->input('username');

        $user->firstname = $request->input('firstname');

        $user->lastname = $request->input('lastname');

        $user->email = $request->input('email');

        $user->role = $request->input('role');

        $user->password = bcrypt($request->input('password'));

        $user->save();

        return response()->json([
            'status' => 200,
            'message' => 'User created successfully',
            'user' => $user
        ], 200);
    }

    public function update(Request $request): JsonResponse
    {
        $user = Auth::user();

        $user->username = $request->input('username', $user->username);

        $user->firstname = $request->input('firstname', $user->firstname);

        $user->lastname = $request->input('lastname', $user->lastname);

        $user->email = $request->input('email', $user->email);

        if ($request->filled('password')) {
            $user->password = bcrypt($request->input('password'));
        }

        $user->save();

        return response()->json([
            'status' => 200,
            'message' => 'User updated successfully',
            'user' => $user
        ], 200);
    }

    public function SetRole(Request $request): JsonResponse
    {

        $auth = Auth::user();
        if ($auth->role != "admin") {
            return response()->json([
                'status' => 401,
                'message' => 'Unauthorized ',
            ]);
        }


        $targetUser = User::findOrFail($request->id);
        $targetUser->update(['role' => $request->role]);

        return response()->json([
            'status' => 200,
            'message' => 'User role updated successfully',
            'user' => $targetUser
        ], 200);
    }

    public function updateById(Request $request, $id): JsonResponse
    {
        $auth = Auth::user();
        if ($auth->role != "admin") {
            return response()->json(['status' => 403, 'message' => 'Forbidden'], 403);
        }

        $target = User::findOrFail($id);

        $data = $request->validate([
            'username'  => 'sometimes|string|max:255',
            'firstname' => 'sometimes|string|max:255',
            'lastname'  => 'sometimes|string|max:255',
            'email'     => 'sometimes|email|max:255|unique:users,email,' . $target->id_user . ',id_user',
            'role'      => 'sometimes|in:admin,finance,invoice',
            'password'  => 'sometimes|nullable|string|min:6',
        ]);

        if (array_key_exists('username', $data))  $target->username  = $data['username'];
        if (array_key_exists('firstname', $data)) $target->firstname = $data['firstname'];
        if (array_key_exists('lastname', $data))  $target->lastname  = $data['lastname'];
        if (array_key_exists('email', $data))     $target->email     = $data['email'];
        if (array_key_exists('role', $data))      $target->role      = $data['role'];
        if (!empty($data['password'])) {
            $target->password = bcrypt($data['password']);
        }
        $target->save();

        return response()->json([
            'status'  => 200,
            'message' => 'User updated successfully',
            'user'    => $target,
        ], 200);
    }

    public function destroy($id): JsonResponse
    {
        $auth = Auth::user();
        if ($auth->role != "admin") {
            return response()->json(['status' => 403, 'message' => 'Forbidden'], 403);
        }
        if ((int) $auth->id_user === (int) $id) {
            return response()->json(['status' => 422, 'message' => 'You cannot delete your own account'], 422);
        }

        $target = User::findOrFail($id);
        $target->tokens()->delete();
        $target->delete();

        return response()->json([
            'status'  => 200,
            'message' => 'User deleted successfully',
            'id_user' => (int) $id,
        ], 200);
    }
}
