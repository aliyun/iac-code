# 静态网站托管与内容分发

返回 [OSS 产品指南](knowledge://clouds/aliyun/products/oss/oss.md)。

## 何时采用

需要把 HTML、CSS、JavaScript 等静态文件发布为可在线浏览的网站，或分发前端静态资源、且不想维护 Web 服务器时采用。涉及上传、鉴权和跨域的应用读写见 [应用接入 OSS](knowledge://clouds/aliyun/products/oss/application-integration.md)。

## 静态网站配置

- 通过 `WebsiteConfigurationV2` 配置默认首页与错误页：传统多页站点默认首页如 `index.html`、404 页如 `error.html`，错误文档响应码通常为 404。
- SPA 单页应用把 404 页指向应用入口（如 `index.html`）并将错误文档响应码设为 200，保证前端路由刷新可用。
- 仅用 Bucket 域名访问 HTML 时浏览器会当作下载；要在线浏览需绑定自定义域名，中国内地节点还需完成 ICP 备案。
- 若直接开放 Bucket 的静态网站供匿名访问，按 [Bucket 访问控制](knowledge://clouds/aliyun/products/oss/bucket-access-control.md) 核对生效的公共访问阻断和 public-read 权限。Bucket 内只放公开资源，敏感数据放独立私有 Bucket。

[静态网站托管](https://help.aliyun.com/zh/oss/user-guide/hosting-static-websites) · [Bucket ACL](https://help.aliyun.com/zh/oss/user-guide/oss-bucket-acl) · [资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)

## CDN 加速组合

- 跨地域或高并发访问静态资源时，为 Bucket 绑定 CDN 域名加速；回源协议选择 HTTPS，私有 Bucket 使用回源鉴权，不把公共读当作唯一防护。
- 缓存策略按内容变化频率区分：图片、JS、CSS 等不易变资源用较长 TTL，HTML 等频繁更新内容用较短 TTL 或配合刷新机制。
- CDN 源站选择、条件回源与鉴权细节见 [CDN 多源站、条件回源与私有 OSS 鉴权](knowledge://clouds/aliyun/products/cdn/origins.md)。

## 易错边界

- 关闭阻止公共访问后，误配置 ACL 或 Policy 可能造成数据公开；调整后核对阻断与 ACL 状态。
- 浏览器跨域上传或读取需要 `CORSConfiguration`，其判断与配置归应用接入场景，见 [应用接入 OSS](knowledge://clouds/aliyun/products/oss/application-integration.md)。
- 自定义域名未备案或解析未生效时静态网站不可用；交付前验证域名访问与错误页表现。
