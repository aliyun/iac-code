# 选购付费解析实例（ALIYUN::DNS::Instance）

相关专题：[域名接入托管与分组管理](knowledge://clouds/aliyun/products/dns/dns-domain-onboarding.md)、[维护公网权威解析记录](knowledge://clouds/aliyun/products/dns/dns-domain-records.md)。

## 何时采用

需要付费版本能力时新购云解析实例：版本规格、DNS 攻击防护档位、可绑定域名额度、包年包月时长与续费方式。为已托管域名添加解析记录不需要声明本资源；只读查询已有域名也不需要。

## 依赖与前提

- 计费类资源，创建即产生订阅时长与续费行为，先确认版本与时长再声明。
- 本资源输出的是云解析付费解析实例的 `InstanceId`；GTM 地址池与访问策略的 `InstanceId` 指全局流量管理实例。两者用途不同，离线资料未说明能否互换，不要把本资源的输出直接当作 GTM 实例 ID 使用，按目标资源定义核对。

## 会改变选型的约束

- **版本创建后只支持升级**：`Version` 官方列出 `version_personal`、`version_enterprise_basic`、`version_enterprise_advanced`、`version_cached_basic`（描述摘录不完整，完整语义见官方定义）。选低版本后再想降级不是原地修改能解决的，选型时按目标能力一次到位。
- **实例类型与版本配套**：`InstanceType` 可选，`HostedPublicZone`（托管公网 Zone）或 `CachedPublicZone`（缓存公网 Zone）；官方 `Version` 描述按“创建托管公网 Zone”等场景分别说明，跨场景组合前查官方定义。
- **防护档位**：`DNSSecurity` 必填，允许值 `no`、`basic`、`advanced`；`no` 表示不提供 DNS 攻击防护，`basic` 为基础防护（描述摘录不完整，`advanced` 的具体能力查官方定义）。
- **域名额度**：`DomainNumbers` 必填，范围 1–100。
- **时长与单位耦合，且存在版本差异**：`PeriodUnit` 为 `Year` 或 `Month`；`Period` 的 `AllowedValues` 为 `[1, 2, 3, 6]`，官方描述为按月取 1、2、3、6，按年取 1、2，而部分文档文字写作按年取 1、2、3。按年购买时以目标官方 schema 核对为准，不据此改动既有模板中用户已指定的取值。
- **可选行为**：`RenewalStatus`（`AutoRenewal` 自动续费 / `ManualRenewal` 手动续费）、`Domain`（绑定域名，多个用英文逗号分隔）。不需要时不主动补默认值。

## 可引用输出与局部写法

输出属性为 `InstanceId`。

```yaml
Resources:
  <实例逻辑ID>:
    Type: ALIYUN::DNS::Instance
    Properties:
      Version: <版本规格>
      DNSSecurity: <no|basic|advanced>
      DomainNumbers: <整数，1–100>
      PeriodUnit: <Year|Month>
      Period: <整数，与单位配套并核对官方允许值>
Outputs:
  <输出名>:
    Value:
      Fn::GetAtt: [<实例逻辑ID>, InstanceId]
```

## 来源

https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-instance
