# 邮件推送（Direct Mail）

邮件推送（Direct Mail）是构建在阿里云上的电子邮件发送服务，用于快速、精准地发送事务邮件、通知邮件和批量邮件（[官方产品指南](https://help.aliyun.com/zh/direct-mail/)）。发信域名是发信配置的基础对象。在 ROS 中，本产品可编排的对象是发信域名：`ALIYUN::DirectMail::Domain` 创建发信域名；`DATASOURCE::DirectMail::Domain` 按域名 ID 查询已存在的域名，只查询、不创建。发信地址、邮件模板等其余能力不在本页 ROS 资源范围内，需要时查官方产品文档。

## 核心选型：新建域名还是复用已有域名

| 场景 | 选择 | 详细操作 |
| --- | --- | --- |
| 域名尚不存在，由本栈创建并维护 | `ALIYUN::DirectMail::Domain`，必填 `DomainName` | [创建发信域名](knowledge://clouds/aliyun/products/directmail/domain-create.md) |
| 域名已存在（控制台或先前栈创建），只需读取信息或作输出 | `DATASOURCE::DirectMail::Domain`，必填 `DomainId`，域名 ID 由调用方通过参数传入 | [查询与复用已有发信域名](knowledge://clouds/aliyun/products/directmail/domain-lookup.md) |
| 同栈先创建、再查询并输出 | 创建资源 + 数据源；数据源 `DomainId` 经 `Fn::GetAtt` 引用创建资源的 `DomainId`，形成先创建后查询的隐式依赖 | 见[查询专题](knowledge://clouds/aliyun/products/directmail/domain-lookup.md) |
| 按环境或开关决定是否创建/查询 | 上述资源条目加 `Condition`，资源与相关输出使用同一条件 | [按环境条件启用发信资源](knowledge://clouds/aliyun/products/directmail/conditional-resources.md) |

域名已存在时优先查询复用，不要重复创建。

## 关键约束

- 数据源是只读查询：查询输入为 `DomainId` 而非 `DomainName`，且域名必须已存在；需要新域名时不能拿数据源顶替创建资源。
- 创建资源在官方摘要中确认的必填输入仅 `DomainName`；其他属性先核对官方资源定义再写入，不凭印象添加。
- 两类资源的 `Fn::GetAtt` 可用输出一致，覆盖域名 ID、DNS 记录值（如 `DnsMx`、`DnsSpf`、`DnsTxt`）与验证状态（如 `CnameAuthStatus`、`MxAuthStatus`、`SpfAuthStatus`、`IcpStatus`）字段。创建或查询成功不代表域名已验证、可发信；是否可用应结合验证状态字段与产品文档判断。完整返回值清单见[查询专题](knowledge://clouds/aliyun/products/directmail/domain-lookup.md)。
- 数据源可选属性 `RefreshOptions`（AllowedValues：`Always`、`Never`）只控制资源栈更新时的刷新行为，仅在场景需要时显式启用，不主动补默认值，语义见[查询专题](knowledge://clouds/aliyun/products/directmail/domain-lookup.md)。

## 导航与字段核对入口

- 通用 ROS 写法见共享 Wiki：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)（常用函数、条件部署）、[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)（`AssociationProperty`、参数分组）。
- 本页与专题依据官方资源页整理：[ALIYUN::DirectMail::Domain](https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-domain#concept-f465378)、[DATASOURCE::DirectMail::Domain](https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domain)。未覆盖的属性、取值范围或格式约束，查询上述官方页或 ROS `GetResourceType` 资源 schema 确认；摘录只给出部分取值时不构成完整枚举，不据此推断缺失细节。
