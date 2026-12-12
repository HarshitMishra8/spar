// BUG: recurrence uses dp[i-2] (cooldown of 1 field) instead of dp[i-3] (cooldown of 2 fields)
#include <bits/stdc++.h>
using namespace std;
int main(){
    int n; scanf("%d",&n);
    vector<long long> a(n+1), dp(n+1,0);
    for(int i=1;i<=n;i++) scanf("%lld",&a[i]);
    for(int i=1;i<=n;i++){
        long long take=a[i]+(i>=3?dp[i-2]:0);
        dp[i]=max(dp[i-1],take);
    }
    printf("%lld\n",dp[n]);
}