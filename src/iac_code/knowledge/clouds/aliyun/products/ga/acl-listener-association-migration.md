# 监听访问控制配置迁移与既有资源保护

Schema 查询与临时故障处理见[IaC 资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)；只读查询入口见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。

用 `ALIYUN::GA::AclsListenerAssociation` 为监听关联访问控制策略组（ACL）。静态约束来自[ROS `ALIYUN::GA::AclsListenerAssociation` 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-aclslistenerassociation)；生成与变更前仍须核对当前 Schema、真实云端配置和业务授权范围。

## 先区分新建、迁移与只读查询

该资源用于**把访问控制策略组（ACL）关联到监听**，是创建型关联资源，不是只读查询；它不创建监听，也不创建或填充策略组及其 IP 条目。填写现有 ID 只表达期望配置，不证明 ROS 已导入或接管现有关联，也不保证自动去重或完成流量切换。

- **同栈新建**：监听与 ACL 策略组先由各自资源、控制台或 API 建立，本资源只建立关联，ID 取自对应资源实际返回值或用户确认的真实查询结果，不在本资源上拼出缺失依赖。
- **复用已有依赖**：核对监听 ID 属于预期 GA 实例，策略组 ID 使用用户确认或真实查询结果，并逐组核对其 IP 条目与现有关联；不要为补齐模板新建未获授权的策略组或监听。
- **迁移已有配置**：记录现有关联的监听、策略组、访问控制类型和组内 IP/地址段，并核对原模板与栈状态，明确纳入模板及继续由原方式管理的范围。需要导入或接管时，先确认当前 ROS 是否支持相应流程并单独验证；路径未确认时按新建关联理解，评估新旧关联并存、切换和回退。
- **只查询现状**：使用当前 GA OpenAPI 的只读接口，不能用创建型关联资源代替查询；创建资源与只读查询支持的返回属性分别按各自文档核对。

## 迁移前核对

1. 确认是否获准调整访问控制类型、替换策略组或修改监听。仅迁移时保留原配置。
2. 用 GA 只读 API 核对监听所属实例、已关联的策略组、访问控制类型和组内 IP 条目。超过两组时请用户确认拆分或调整方案。
3. **空组风险**：所选策略组没有任何 IP 地址或地址段时，白名单和黑名单都会转发全部请求。变更后再次查询组内条目和关联状态。
4. 用 `GetResourceType` 核对必填属性、列表类型、可更新性和 `Fn::GetAtt` 返回值。查询失败时核对接口、地域和参数，区分临时故障、空结果、无权限和资源不存在。

## 属性与变更限制

- `AclType`：访问控制类型，必填且不允许更新，取值 `white`（白名单）或 `black`（黑名单）。白名单仅转发来自所选策略组中 IP 地址或地址段的请求，适用于只允许特定 IP 访问的场景；官方明确提示设置白名单存在业务风险，一旦设置就只有名单内 IP 可以访问监听。黑名单不转发名单内来源的请求，适用于只限制某些特定 IP 访问的场景。选择前核对策略组条目是否为空、是否包含调用方真实出口 IP，不只凭类型名称判断影响。
- `AclIds`：访问控制策略组 ID 列表，必填且不允许更新，最多关联 2 个（当前 Schema 摘要为 1–2 项）。它是策略组 ID 列表，不是 IP 地址列表、监听 ID 或 GA 实例 ID；`AclType` 只选择白名单/黑名单语义，不代替组内条目核对。
- `ListenerId`：监听 ID，必填且不允许更新，指向目标 GA 实例下的监听。
- 保留调用方指定的参数类型、`Ref`、`Fn::GetAtt`、条件和下游引用。

## 参数类型与取值限制

- 逐项核对 `AclType`、`AclIds`、`ListenerId` 的调用方参数名与 `Ref` 目标，防止把另一个资源的输入误接；`AclIds` 是策略组 ID 列表，外部输入用一个 `Json` 参数整体承载并整体引用，不拆成多个字符串，也不把 IP 条目当作策略组 ID。
- 调用方仅要求类型遵循资源定义或限定不额外加字段时，不为 `AclType` 补写 `white`/`black` 枚举，也不把取值范围展开成枚举。
- 参数层通用纪律（类型映射与列表整体承载、`Default` 与 `Required`、`NoEcho`、未点名字段、`AllowedValues` 只落实点名项）见[IaC 资源定位与校验的参数约束](knowledge://clouds/aliyun/products/ga/resource-schema.md)。

## 变更与回退

`AclType`、`AclIds`、`ListenerId` 均必填且不允许更新。调整访问控制类型、任一策略组或监听时：

1. 比较现有关联与目标配置，不假定保存模板或重复提交即可原地生效；重复提交同一模板不能让不可更新字段生效。
2. 通过当前 ROS 支持的变更预览确认替换、重建或重新关联的实际行为，评估新旧关联并存期间的白名单/黑名单效果、空组风险、放行范围变化、下游引用、业务中断和回退。
3. 只在已验证的变更路径下受控切换；旧关联的停用、删除与回退是显式计划，不能靠删除无关资源或改绑其他监听规避冲突。

## 既有资源保护

迁移范围只有监听访问控制时，不得为消除冲突或通过校验而静默修改、删除或重建既有 `ALIYUN::GA::Listener`、`ALIYUN::GA::CertificatesListenerAssociation`、`ALIYUN::GA::EndpointGroup`、`ALIYUN::GA::EndpointGroups`、`ALIYUN::GA::ForwardingRules`、`ALIYUN::GA::Domain`、`ALIYUN::GA::IpSets`、`ALIYUN::GA::BasicAccelerateIp`，也不顺带改变监听协议端口、监听扩展证书关联、转发规则、域名关联与 DNS 记录、加速地域、带宽或基础型加速 IP。确需调整时另列授权范围，并评估业务影响与回退。转发规则的迁移边界见[转发规则配置迁移与既有资源保护](knowledge://clouds/aliyun/products/ga/forwarding-rules-migration.md)；监听扩展证书关联的配置与变更边界见[HTTPS 监听扩展证书配置与排查](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md)。

## 输出、条件与校验边界

- 创建型 `ALIYUN::GA::AclsListenerAssociation` 的可用返回属性为 `AclIds` 与 `ListenerId`，用 `Fn::GetAtt` 读取；不能用输入参数、`Ref` 或只读查询响应字段替代，也不能套用只读接口的返回清单。
- 资源按调用方条件启用时，引用它的输出使用一致的有效条件，避免资源未启用时求值；只调整启用分支时复用调用方指定的既有条件，并保留未授权变更的参数、属性和其他字段。
- 本地 JSON 解析、ROS 结构校验或 Schema 检查只确认相应结构，不证明现有关联已导入或接管，也不承诺云端创建、替换或流量切换成功；实际结果以变更预览和云端状态查询确认，并在变更后核对关联类型、策略组与组内条目。查询失败、查询为空和资源不存在是不同结论，无法确认时如实报告，不推断能力不存在，也不静默改用另一套 IaC。

完整属性、约束和可运行示例见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-aclslistenerassociation)。
