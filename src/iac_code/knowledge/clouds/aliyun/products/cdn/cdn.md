# 阿里云 CDN 选型与接入指南

## 适用场景与边界

- CDN 将可缓存的源站内容分发到边缘节点，适合图片、脚本、下载文件等静态资源；缓存未命中或过期时仍需回源，不替代应用服务器或对象存储。
- 缓存策略取决于内容的更新频率、实时性和访问权限。动态、个性化响应不能直接套用公共静态资源的缓存规则。

## 接入与常用配置

- 区分用户访问的加速域名、CDN 分配的 CNAME 和源站地址。完成域名归属验证后，将加速域名解析到 CDN CNAME；只创建域名资源不会切换用户流量。
- 加速区域按访问者分布选择，并核实对应区域的域名备案等要求。源站类型、地址、HOST、协议和端口须与实际服务匹配。
- 用户到 CDN 的 HTTPS 与 CDN 到源站的 HTTPS 分别配置；前者需要加速域名的有效证书，后者取决于源站能力。
- 按内容更新方式配置缓存时间、刷新或预热；缓存规则与回源路由是不同配置，不能用缓存目录代替源站分流。
- 费用同时考虑 CDN 加速、已启用的增值服务和源站回源开销，具体计费方式与价格以当前产品说明和询价为准。

## 重要最佳实践

- 公共静态资源按更新频率设置缓存；登录态、用户专属和实时响应不套用公共缓存策略，不为提高命中率而统一忽略源站的不缓存标头。
- 同名资源更新且需立即生效时，刷新对应范围；能接受缓存时效的按既定过期策略更新。热点资源按需预热，避免无必要的全站刷新。
- 私有 OSS 回源只保护源站访问，CDN 缓存默认公开可读。受控下载另配 URL 鉴权，Referer 防盗链用于降低盗刷风险，不能替代用户身份鉴权。
- 切换 CNAME 前先验证关键访问路径和回源 HOST；使用 HTTPS 时核对证书与回源设置。检查条件规则命中与未命中时的源站，避免配置存在但请求走错源站。
- 上线后关注缓存命中率、回源流量、错误响应和费用变化；CDN 与源站费用分别估算，不把静态资源缓存命中当作源站费用归零。

## 相关知识

- 使用 ROS 创建或查询 CDN 域名时，读取 [ROS 资源与数据源](knowledge://clouds/aliyun/products/cdn/ros-resources.md)：资源属性、返回值、引用依赖与最小示例。

- 涉及多源站、按请求条件分流或私有 OSS 时，读取 [回源与私有 OSS](knowledge://clouds/aliyun/products/cdn/origins.md)。
- 使用 ROS 时，读取 [模板规范](knowledge://clouds/aliyun/products/ros/ros-template.md) 和 [参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)；资源属性与功能支持以当前 Schema 为准。

官方参考：[产品概述](https://help.aliyun.com/zh/cdn/product-overview/what-is-alibaba-cloud-cdn)、[接入指引](https://help.aliyun.com/zh/cdn/getting-started/getting-started)、[缓存策略](https://help.aliyun.com/zh/cdn/user-guide/configure-the-cdn-cache-expiration-time)、[刷新与预热](https://help.aliyun.com/zh/cdn/user-guide/refresh-and-prefetch-resources/)、[切换前验证](https://help.aliyun.com/zh/cdn/test-whether-a-domain-name-is-accessible)、[功能与访问保护](https://help.aliyun.com/zh/cdn/product-overview/product-function-node-cdn)、[私有 OSS 回源](https://help.aliyun.com/zh/cdn/user-guide/grant-alibaba-cloud-cdn-access-permissions-on-private-oss-buckets)。
