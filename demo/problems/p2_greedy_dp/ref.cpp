#include <bits/stdc++.h>
using namespace std;
int main(){
    int n; scanf("%d",&n);
    vector<long long> a(n+1), dp(n+1,0);
    for(int i=1;i<=n;i++) scanf("%lld",&a[i]);
    for(int i=1;i<=n;i++){
        long long take=a[i]+(i>=4?dp[i-3]:0);
        dp[i]=max(dp[i-1],take);
    }
    printf("%lld\n",dp[n]);
}