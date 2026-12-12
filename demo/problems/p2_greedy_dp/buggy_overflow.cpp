// BUG: dp values stored in int, overflow when the total coins exceed 2^31-1
#include <bits/stdc++.h>
using namespace std;
int main(){
    int n; scanf("%d",&n);
    vector<int> a(n+1), dp(n+1,0);
    for(int i=1;i<=n;i++) scanf("%d",&a[i]);
    for(int i=1;i<=n;i++){
        int take=a[i]+(i>=4?dp[i-3]:0);
        dp[i]=max(dp[i-1],take);
    }
    printf("%d\n",dp[n]);
}