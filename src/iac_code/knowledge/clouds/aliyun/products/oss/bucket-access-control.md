# Bucket 访问控制

返回 [OSS 产品指南](knowledge://clouds/aliyun/products/oss/oss.md)。

## 何时采用

需要确定 Bucket 读写权限、公共访问阻断、匿名访问来源限制，或排查“配置了公共授权但访问仍被拒绝”时使用本专题。应用以什么身份读写、RAM Policy 语法与对象级授权见 [应用接入 OSS](knowledge://clouds/aliyun/products/oss/application-integration.md)。

## ACL 分级与默认阻断

- private：所有请求需鉴权，新建 Bucket 的默认与推荐状态，适合生产数据。
- public-read：匿名可读，写入仍需鉴权；仅用于确需公开的静态资源。
- public-read-write：匿名可读写，易导致数据外泄与费用失控，不用于生产。
- 创建 Bucket 时默认开启“阻止公共访问”，此时 Bucket ACL 只能保持 private；设置 public-read 或 public-read-write 前必须先关闭该开关。开启阻断后，公共 Bucket Policy 与公共 ACL 不生效。
- ROS 中用 `ALIYUN::OSS::Bucket` 的 `AccessControl` 设置 ACL（取值 private / public-read / public-read-write），用 `BlockPublicAccess` 管理同栈 Bucket 的阻断开关；`ALIYUN::OSS::BucketPublicAccessBlock` 可把单个 Bucket 的阻断作为独立资源管理，其 `Bucket` 必填（可用参数，或对同栈 `ALIYUN::OSS::Bucket` 用 `Fn::GetAtt` 取 `Name`），`BlockPublicAccess` 必填、`true` 表示启用，输出属性 `BlockPublicAccess` 用于查询当前状态。

[Bucket ACL](https://help.aliyun.com/zh/oss/user-guide/oss-bucket-acl) · [权限与访问控制概述](https://help.aliyun.com/zh/oss/user-guide/permissions-and-access-control-overview) · [Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket) · [BucketPublicAccessBlock schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucketpublicaccessblock)

## 授权方式选择

- 优先为应用和用户使用 RAM 身份（角色或受限凭证）授权；公共读只放开匿名读取，不是应用授权方案。
- 按最小权限授予目标 Bucket 或前缀的必要操作（如 `oss:PutObject`、`oss:GetObject`），删除 Bucket 等高危操作不默认授予应用。
- 临时授权使用签名 URL 或 STS，并控制有效期与操作范围；长期运行的应用不要把一次性 STS 值当作固定凭证。
- Policy 语法、资源范围与对象级/桶级操作差异见 [应用接入 OSS](knowledge://clouds/aliyun/products/oss/application-integration.md)，避免两处重复维护。

## 防盗链（Referer）

- 对外提供公共读资源时，通过 `RefererConfiguration` 配置 Referer 黑名单 / 白名单与是否允许空 Referer；黑名单优先级高于白名单。
- `AllowEmptyReferer: false` 拒绝不带 Referer 的直接访问；按实际客户端入口选择，避免把合法访问全部拦截。
- 防盗链规则只对匿名访问和携带签名的 URL 请求生效，携带 Authorization 的请求不校验 Referer；因此它不能替代身份授权，私有数据的访问控制仍以 ACL 与 Policy 为主。

[防盗链](https://help.aliyun.com/zh/oss/user-guide/hotlink-protection) · [Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)

## 易错边界

- 阻断与公共 ACL 冲突：静态网站等公共读方案必须显式关闭阻断，且只放公开资源，敏感数据放独立私有 Bucket。
- CDN 场景区分回源鉴权与访问鉴权：私有 Bucket 经 CDN 分发需配置回源授权，见 [CDN 多源站、条件回源与私有 OSS 鉴权](knowledge://clouds/aliyun/products/cdn/origins.md)。
- 定期审计 Bucket ACL、Policy 与阻断开关，防止权限漂移；发现异常公共授权时先恢复阻断，再排查来源。
