# CDN 接入切换与缓存运维

新域名接入 CDN、切换用户流量、调整缓存与访问策略，或排查命中率、回源与费用异常时读取本页。回源分流与私有 OSS 决策见[回源与私有 OSS](knowledge://clouds/aliyun/products/cdn/origins.md)，ROS 字段与返回值见[用 ROS 创建与查询加速域名](knowledge://clouds/aliyun/products/cdn/ros-resources.md)。

## 接入与流量切换

- 区分三个对象：用户访问的加速域名、CDN 分配的 CNAME、真实源站地址。完成域名归属验证后，将加速域名解析到 CDN CNAME；只创建域名资源不会切换用户流量（[接入指引](https://help.aliyun.com/zh/cdn/getting-started/getting-started)）。
- 源站类型、地址、HOST、协议和端口须与实际服务匹配；多源站分流与回源 HOST 设计见[回源与私有 OSS](knowledge://clouds/aliyun/products/cdn/origins.md)。
- 用户到 CDN 的 HTTPS 与 CDN 到源站的 HTTPS 分别配置：前者需要加速域名的有效证书，后者取决于源站能力。
- 切换 CNAME 前先验证关键访问路径和回源 HOST；使用 HTTPS 时核对证书与回源设置；检查条件规则命中与未命中时的源站，避免配置存在但请求走错源站（[切换前验证](https://help.aliyun.com/zh/cdn/test-whether-a-domain-name-is-accessible)）。

## 缓存、刷新与预热

- 公共静态资源按更新频率设置缓存时间；登录态、用户专属和实时响应不套用公共缓存策略，不为提高命中率而统一忽略源站的不缓存标头（[缓存策略](https://help.aliyun.com/zh/cdn/user-guide/configure-the-cdn-cache-expiration-time)）。
- 缓存规则与回源路由是不同配置，不能用缓存目录代替源站分流。
- 同名资源更新且需立即生效时，刷新对应范围；能接受缓存时效的按既定过期策略更新。热点资源按需预热，避免无必要的全站刷新（[刷新与预热](https://help.aliyun.com/zh/cdn/user-guide/refresh-and-prefetch-resources/)）。

## 访问保护

- 私有 OSS 回源只保护源站访问，CDN 缓存默认公开可读；授权与开关见[回源与私有 OSS](knowledge://clouds/aliyun/products/cdn/origins.md)。
- 受控下载另配 URL 鉴权；Referer 防盗链用于降低盗刷风险，不能替代用户身份鉴权（[功能与访问保护](https://help.aliyun.com/zh/cdn/product-overview/product-function-node-cdn)、[私有 OSS 回源](https://help.aliyun.com/zh/cdn/user-guide/grant-alibaba-cloud-cdn-access-permissions-on-private-oss-buckets)）。

## 上线后观测与费用

- 关注缓存命中率、回源流量、错误响应和费用变化；CDN 与源站费用分别估算，不把静态资源缓存命中当作源站费用归零。
- 费用同时考虑 CDN 加速、已启用的增值服务和源站回源开销，具体计费方式与价格以当前产品说明和询价为准。
