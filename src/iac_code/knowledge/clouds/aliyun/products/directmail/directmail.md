# 邮件推送（DirectMail）

邮件推送（Direct Mail）是构建在阿里云基础之上的电子邮件发送服务，用于事务邮件、通知邮件和批量邮件的发送（[产品文档](https://help.aliyun.com/zh/direct-mail/)）。发信域名是邮件发送时的“身份证”（SMTP 会话中 Mail-From 的后缀），每个账户必须有发信域名，且域名要完成 DNS 配置并验证通过后才可用（[如何配置发信域名](https://help.aliyun.com/zh/direct-mail/user-guide/configurations/)）。IP 白名单用于限制允许发信的来源 IP。本页是 ROS 编排的产品入口：先按场景选资源，具体配置与排查判断进对应专题。

## 资源选型

- `ALIYUN::DirectMail::Domain`：创建发信域名。需要在栈内新登记发信域名时选用；唯一必填输入为 `DomainName`，官方属性表标注不允许更新，域名要在创建时规划好。创建成功不代表验证通过或可发信，之后还需完成 DNS 配置与验证。命名约束、产品侧配额与占用限制、验证判断见[发信域名创建、查询与验证](knowledge://clouds/aliyun/products/directmail/domain-setup.md)。
- `DATASOURCE::DirectMail::Domain`：按 `DomainId` 查询一个已存在的发信域名，本身不创建域名。复用模板外已有域名、或需要把域名 DNS 配置与验证状态读作模板输出时选用；查询输入是 `DomainId` 而非 `DomainName`。同栈引用与参数传入两种接线、刷新策略见[发信域名创建、查询与验证](knowledge://clouds/aliyun/products/directmail/domain-setup.md)。
- `ALIYUN::DirectMail::Ipfilter`：添加 IP 白名单条目。需要把调用方指定的 IP 加入白名单时选用；唯一必填输入为 `IpAddress`，支持单个 IP、IP 区间或 CIDR 网段。可独立声明，官方 schema 未给出对域名资源的必填依赖；创建条目不等于启用 IP 保护，启用是控制台设置。输入格式、返回值与启用顺序见[IP 白名单管理](knowledge://clouds/aliyun/products/directmail/ip-whitelist.md)。

资源 schema：[Domain](https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-domain#concept-f465378)、[Domain 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domain)、[Ipfilter](https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-ipfilter#concept-c95b6af)。

## 关键约束与操作判断

- 新建还是复用：域名尚未接入邮件推送时用 `ALIYUN::DirectMail::Domain` 同栈创建；已在模板外创建并接入的域名用数据源查询复用，不要重复创建。只需输出新建域名属性（如 `DomainId`）时，直接对域名资源 `Fn::GetAtt`，不必额外加数据源。
- 两类域名资源共用一份 `Fn::GetAtt` 返回值列表（18 项）；`ALIYUN::DirectMail::Ipfilter` 只有自身 3 项返回值，两份列表不可混用。注意官方原文拼写 `TracefRecord`、`IpfilterId`（不是 `IpFilterId`），逐项对照见各专题。
- 启用 IP 保护前先把全部发信 IP 加入白名单，启用后不在白名单内的 IP 发信会被限制；操作顺序与条目数量限制见[IP 白名单管理](knowledge://clouds/aliyun/products/directmail/ip-whitelist.md)。
- 按环境开关条件化创建或查询时，资源与其输出带同一 `Condition`，避免条件不成立时输出引用不存在的资源；`Fn::Equals`、`AllowedValues` 等通用写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 查询顺序与临时故障

1. 先读本页完成选型，再按需读取对应专题；字段含义、取值范围或版本差异未覆盖时，查 ROS `GetResourceType` 资源 schema 或专题内链接的官方资源页确认，不凭印象补字段。
2. 控制台流程、校验语义等产品行为问题查专题内链接的官方用户指南；通用 ROS 函数、条件部署与参数元数据写法查下方共享 Wiki 页面。
3. API 元数据或文档搜索出现临时故障（如 `temporarily unavailable`、域名解析失败）时，短暂等待后对同一调用重试一次；仍失败则如实说明，继续可离线核实的部分，并注明未能在线核实的范围，不据此判定该 API 不受支持。

## 相关页面（共享 Wiki）

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：常用函数、条件部署等通用写法。
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty`、`Label`、参数分组。
