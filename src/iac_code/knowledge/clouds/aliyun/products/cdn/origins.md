# CDN 回源与私有 OSS

域名资源字段与返回值见[用 ROS 创建与查询加速域名](knowledge://clouds/aliyun/products/cdn/ros-resources.md)。

## 源站与分流

- 基本源站的优先级和权重用于主备与负载分担，不表示按 URL 路径选择不同内容源。
- 按路径、请求头等条件回源时，使用规则引擎条件并关联条件源站；未命中时由基本源站兜底。分流路径须与实际对象键对应，必要时配置 URI 重写。
- 同一加速域名可通过多个域名功能配置实现条件分流，不必为每个源站新增加速域名。独立静态域名会改变访问 URL、DNS 和应用引用方式，属于接入设计变化，不能作为同域名分流的等价替代。
- 条件源站与高级回源互斥；规则引擎的 URI 通配符能力不能套到高级回源的 Path 精确匹配上。功能开通情况和限制按当前账号核实。
- 每条分流链路分别配置源站、HOST、协议和端口，避免把一个源站的 HOST 全局套用到其他源站。
- 条件源站 `origin_dns_host` 只选择回源地址，不设置 HTTP HOST。使用 `origin_host` 为对应源站设置 HOST：`origin` 为源站地址，`host` 为实际虚拟主机域名或 `ali_follow_origin`（跟随源站地址）。`origin=all` 会作用于所有源站，仅在各源站确实适用同一 HOST 策略时使用。
- 控制台可为 OSS 源站自动开启默认回源 HOST，但默认 HOST 也会作用于未单独指定 HOST 的其他源站。混合应用服务器与 OSS 时，应分别确定 HOST，不能把这一默认行为当作链路隔离保证；HTTPS 回源还要核对 SNI 与源站证书。

## 私有 OSS 回源

- 使用 Bucket 公网域名并将源站类型设为 OSS；公网域名存在不表示 Bucket 公开可读。条件源站使用 OSS 时，也须将该地址加入基本源站信息；回源 HOST 应与对应 Bucket 域名一致。
- 保持 Bucket 私有，同时完成 CDN 访问 OSS 的服务授权，并在加速域名开启私有 Bucket 回源。同账号通常使用 STS 服务授权，无需填写长期密钥；跨账号另核实授权方式和 Bucket Policy。
- 同账号的服务授权使用 RAM 角色 `AliyunCDNAccessingPrivateOSSRole`，信任主体为 `cdn.aliyuncs.com`，附加 OSS 只读权限。可通过 RAM `GetRole` 及角色策略查询核实已有授权；确需新建时可用 `ALIYUN::RAM::Role` 表达信任策略与权限，并让私有回源配置依赖授权完成。已有角色不重复创建，也不覆盖账号原有策略；无权核实时明确授权前提，不能改成公共读来绕过。
- 域名功能 `l2_oss_key` 的 `private_oss_auth=on` 才是私有回源开关，自动生成的 `oss_auth` 不能替代它。CDN 回源鉴权与用户访问 CDN 的 URL 鉴权相互独立。

## ROS 表达要点

- `ALIYUN::CDN::Domain` 的 `OriginServers` 设置基本源站；`ALIYUN::CDN::DomainConfig` 的 `FunctionList` 设置域名功能。具体属性与参数查当前 Schema 和功能函数文档，不直接照搬 OpenAPI 字段。
- 同域名条件分流的资源依赖是 `Domain → DomainConfig(condition) → DomainConfig(origin_dns_host / origin_host)`；后两个是同一域名的配套配置。条件源站的 `ParentId` 关联规则 ConfigId；目标 Schema 支持时直接引用，例如 `ParentId: !GetAtt Rule.ConfigId`。
- 单域名、单条规则可使用 `ConfigId`；批量返回的 `DomainConfigList` 应按域名和功能核对，且必须唯一定位。存在同名功能的多条规则时，应独立声明或核实规则详情，不能任取第一项。实际可用输出以目标环境 Schema 为准。

`condition` 的 `rule` 参数通过 JSON 字符串传递。本例的 URI `contains` 匹配使用列表形式的 `matchValue`；其他匹配类型按接口定义处理，不一律要求列表。下面示意同域名的规则、地址与 HOST 联动，后两项绑定同一个条件；省略域名、Bucket 等业务资源，路径按实际业务生成：

```yaml
Rule:
  Type: ALIYUN::CDN::DomainConfig
  DependsOn: SiteDomain
  Properties:
    DomainNames: !Ref DomainName
    FunctionList:
      - FunctionName: condition
        FunctionArgs:
          - ArgName: rule
            ArgValue: '{"name":"static-route","status":"enable","match":{"logic":"and","criteria":[{"matchType":"uri","matchOperator":"contains","matchValue":["/static/"],"negate":false}]}}'
Origin:
  Type: ALIYUN::CDN::DomainConfig
  Properties:
    DomainNames: !Ref DomainName
    FunctionList:
      - FunctionName: origin_dns_host
        ParentId: !GetAtt Rule.ConfigId
        FunctionArgs:
          - ArgName: ali_origin_dns_host
            ArgValue: !GetAtt MediaBucket.DomainName
      - FunctionName: origin_host
        ParentId: !GetAtt Rule.ConfigId
        FunctionArgs:
          - ArgName: origin
            ArgValue: !GetAtt MediaBucket.DomainName
          - ArgName: host
            ArgValue: ali_follow_origin
      - FunctionName: l2_oss_key
        FunctionArgs:
          - ArgName: private_oss_auth
            ArgValue: 'on'
```

这个片段只演示配置依赖。域名资源的 `OriginServers` 仍须同时登记应用源站与 OSS 源站，Bucket 保持私有；条件源站不能替代基本源站登记，账号服务授权和应用分支 HOST 仍须核实。`l2_oss_key` 是域名级开关，不绑定静态路径条件。

官方参考：[基本源站](https://help.aliyun.com/zh/cdn/user-guide/configure-an-origin-server/)、[条件源站](https://help.aliyun.com/zh/cdn/user-guide/configure-a-conditional-origin/)、[默认 HOST](https://help.aliyun.com/zh/cdn/user-guide/configure-the-default-origin-host)、[指定源站 HOST](https://help.aliyun.com/zh/cdn/user-guide/specify-an-origin-host-for-each-origin)、[私有 OSS 回源](https://help.aliyun.com/zh/cdn/user-guide/grant-alibaba-cloud-cdn-access-permissions-on-private-oss-buckets)、[功能函数与参数](https://help.aliyun.com/zh/cdn/developer-reference/parameters-for-configuring-features-for-domain-names)、[ROS DomainConfig](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cdn-domainconfig/)、[ROS RAM Role](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role)。
