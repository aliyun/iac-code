# 把域名绑定到付费解析实例（ALIYUN::DNS::DomainAttachment）

相关专题：[选购付费解析实例](knowledge://clouds/aliyun/products/dns/dns-instance-edition.md)、[域名接入托管与分组管理](knowledge://clouds/aliyun/products/dns/dns-domain-onboarding.md)、[查询账号已有域名](knowledge://clouds/aliyun/products/dns/dns-domains-datasource.md)。

## 何时采用

官方用途是“绑定付费版 DNS 域名到实例”：把一批域名绑定到一个付费解析实例，让这些域名使用该实例的付费版本能力（版本规格、DNS 防护档位等，见[选购付费解析实例](knowledge://clouds/aliyun/products/dns/dns-instance-edition.md)）。本资源只建立绑定关系。

- **免费解析域名升级付费能力**：DNS 攻击防护档位（`DNSSecurity`）与版本规格（`Version`）是付费实例的属性，不是域名或解析记录自带的开关；已托管域名需要这些能力时，要购买实例并把域名绑定到该实例。购买实例时未写可选 `Domain` 的，域名不会随购买自动绑定，绑定是独立一步，由本资源完成；是否绑定成功用 `DescribeInstanceDomains` 核对（见“依赖与前提”），不以栈创建成功推断。
- **一批域名统一挂到同一付费实例**：多个业务域名要集中使用同一实例的版本规格与防护档位时，用 `DomainNames` 列表一次绑定；实例代际与域名额度前提见“依赖与前提”，绑定前逐个确认域名已托管。
- **已有实例补挂域名**：付费实例已由其他模板或控制台购买，调用方传入 `InstanceId`，把新接入或尚未绑定的域名挂到该实例下，不必重复购买实例。
- **同栈新购并绑定**：同栈声明 `ALIYUN::DNS::Instance` 且购买时未写可选 `Domain`，用本资源声明绑定，`InstanceId` 用 `Fn::GetAtt` 取实例输出；适合要把绑定关系与实例生命周期分开管理、或按列表一次绑定多个域名的场景。
- **仅部分环境启用付费绑定**：同一套模板部署到多个环境、只有其中部分环境需要付费能力时（例如正式环境绑定付费实例，预览环境只用免费解析），用 String 参数选择环境，在 `Conditions` 里以 `Fn::Equals` 定义条件并挂到本资源上；条件为 `false` 的资源在创建或更新资源栈时被忽略、不会创建，对应环境既不购买实例也不建立绑定（[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-syntax-1/)）。
- **随购一次绑定的替代路径**：只需购买时顺带绑定的，直接写 `Instance` 的可选 `Domain`（多个域名用英文逗号分隔），不必再声明本资源。同一批域名在两条路径中只选一种，避免绑定关系被重复管理。
- **本资源不做的事**：不购买实例、不新增托管域名、不创建或修改解析记录。只为已托管域名添加解析记录不需要购买或绑定付费实例，直接用 `ALIYUN::DNS::DomainRecord`；托管见[域名接入托管与分组管理](knowledge://clouds/aliyun/products/dns/dns-domain-onboarding.md)，只读盘点已有域名用 `DATASOURCE::DNS::Domains`。
- **与 GTM 区分**：本资源的 `InstanceId` 指云解析付费解析实例；GTM 地址池与访问策略的 `InstanceId` 指全局流量管理实例，两者不是同一对象，不要把 GTM 实例 ID 传给本资源。

## 依赖与前提

- **先有付费解析实例**：本资源不创建实例。同栈新购时用 `Fn::GetAtt` 取 `ALIYUN::DNS::Instance` 的 `InstanceId`；已有实例由 String 参数传入其 ID。
- **域名清单由调用方提供**：尚未在云解析 DNS 托管的域名先按[域名接入托管与分组管理](knowledge://clouds/aliyun/products/dns/dns-domain-onboarding.md)完成接入，所有权验证与注册商处的 NS 委派是模板之外的操作。绑定是否硬性要求域名已托管、与实例同账号，官方资源页未说明，存疑时按官方资源定义与产品文档核对，不要跳过托管直接绑定。
- **实例代际决定能否批量绑定**：官方绑定接口 [BindInstanceDomains](https://help.aliyun.com/zh/dns/api-alidns-2015-01-09-bindinstancedomains) 区分两代实例——`InstanceId` 以 `dns-` 开头的新版实例支持绑定多个域名，域名个数超过实例配置会报错；不以 `dns-` 开头的旧版实例只支持绑定一个域名，已绑定时再绑定为换绑而不是追加。批量绑定前先确认实例代际与剩余额度（新购时 `DomainNumbers` 决定可绑定域名额度，范围 1–100）。
- **条件声明要成套**：按环境条件启用时，引用本资源的输出（如 `Ref` 指向其逻辑 ID）挂同一个条件，条件不满足的环境里绑定与输出一起不生成；条件只控制是否创建，实例 ID 与域名列表参数仍由调用方提供。
- **可检查的输出**：官方 `Fn::GetAtt` 返回值为“无”，不要臆造 `AttachmentId`、`DomainAttachmentId` 之类输出名；栈内需要引用本资源时用 `Ref` 指向其逻辑 ID，官方未展开 `Ref` 的返回值语义，不断言具体云端返回内容。绑定结果要到云端核对：用 [DescribeInstanceDomains](https://help.aliyun.com/zh/dns/api-alidns-2015-01-09-describeinstancedomains)（必填 `InstanceId`，可选 `DomainKeywords` 过滤，`PageSize` 最大 100）查实例绑定域名列表 `InstanceDomains`（项内含 `DomainName`）与总数 `TotalItems`，或看控制台实例详情；只读盘点账号域名可用 `DATASOURCE::DNS::Domains`。资源创建成功不等于绑定已在云端生效，也不等于解析已生效。

## 会改变配置的约束

- **必填集只有两项**：`DomainNames`（List，长度 1–100，空列表不合法）、`InstanceId`（String，官方约束列为“无”，不据此推断 ID 格式校验）。
- **两个属性均不允许更新**：换实例或增删域名都不是原地修改，而是替换绑定对象，按重建规划变更，绑定列表尽量一次规划到位。替换对现有绑定关系的影响官方资料未说明，调整前先确认，不假设“旧绑定自动解除”等云端结果。
- **列表用 Json 参数整体承接**：`DomainNames` 经 `Ref` 传入 Json 参数时，传入的是解析后的域名列表，不是 JSON 字符串；`Instance.Domain` 是逗号分隔字符串，两处写法不能互搬。列表项的逐项格式约束官方未展开，以官方资源定义为准。域名清单不希望在资源栈参数界面明文回显时，可为该 Json 参数设置 `NoEcho: true`，ROS 会遮蔽参数值的显示（[Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）；遮蔽只影响回显，不改变传入的列表内容。
- **两条路径的叠加行为未确认**：同一域名同时写在 `Instance.Domain` 与本资源、或随购绑定后再用本资源追加时的覆盖与冲突行为，官方资料未说明，不要假设一条路径自动接管另一条，先查官方资源定义。
- **绑定只建立归属关系**：不改动解析记录，也不完成 NS 委派；解析记录的实际 TTL 下限受绑定套餐限制，见[维护公网权威解析记录](knowledge://clouds/aliyun/products/dns/dns-domain-records.md)。删除本资源是否即完成解绑，官方资料未说明，需要时先查 [ROS DNS 资源清单](https://help.aliyun.com/zh/ros/dns-resources)与官方定义，不假设删除即解绑。

## 局部写法

最短局部片段（占位符需替换，非完整模板）：

```json
{
  "Type": "ALIYUN::DNS::DomainAttachment",
  "Properties": {
    "DomainNames": {"Ref": "<域名列表Json参数名>"},
    "InstanceId": {"Fn::GetAtt": ["<付费实例逻辑ID>", "InstanceId"]}
  }
}
```

已有实例时 `InstanceId` 改为 `{"Ref": "<实例ID参数名>"}`；域名列表由调用方提供，作为输出引用本资源时用 `{"Ref": "<绑定逻辑ID>"}`。

## 来源

- 资源定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-domainattachment
- 实例与域名额度：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-instance
- 绑定接口与新旧版实例差异：https://help.aliyun.com/zh/dns/api-alidns-2015-01-09-bindinstancedomains
- 绑定结果查询：https://help.aliyun.com/zh/dns/api-alidns-2015-01-09-describeinstancedomains
- 条件与资源创建：https://help.aliyun.com/zh/ros/user-guide/template-syntax-1/
- 参数 NoEcho 遮蔽：https://help.aliyun.com/zh/ros/user-guide/overview-10
