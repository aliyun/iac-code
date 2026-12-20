# 监听访问控制放行方向排查与纠正

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。关联新建、迁移核对、不可更新变更设计与既有资源保护见[监听访问控制配置迁移专题](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)；只读现状查询入口见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。

本页适用于 `ALIYUN::GA::AclsListenerAssociation` 关联访问控制后，放行范围与意图相反，或关联后全部请求仍被转发的排查与纠正。判据来自[ROS `ALIYUN::GA::AclsListenerAssociation` 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-aclslistenerassociation)；生效现状以只读查询确认，不凭模板值或类型名称推断。

## 官方语义与适用前提

- `AclType=white`（白名单）：仅转发来自所选策略组内 IP 地址或地址段的请求，适用于只允许特定 IP 访问；一旦设置，只有名单内 IP 能访问监听。
- `AclType=black`（黑名单）：不转发来自所选策略组内 IP 地址或地址段的请求，适用于只限制某些特定 IP 访问。
- 所选策略组没有任何 IP 地址或地址段时，白名单与黑名单都会转发全部请求。空组风险与迁移核对沿用[迁移专题](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)，本页不重复展开。
- **监听类型前提**：访问控制仅支持智能路由类型监听，按量付费与包年包月标准型均如此，自定义路由监听不适用；先核对监听路由类型，不在不支持的监听上反复重建关联。见[访问控制用户指南](https://help.aliyun.com/zh/ga/user-guide/access-control)与[`AssociateAclsWithListener`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-associateaclswithlistener)。

意图与类型须同时匹配：只放行指定 IP → 选 `white` 并把该 IP 写入策略组；只拦截指定 IP → 选 `black` 并把该 IP 写入策略组。类型决定“名单内来源放行还是拦截”，名单内容决定作用对象；只凭类型名称或只凭名单内容都会误判。配反的后果见下表（如想放行却配 `black`，该 IP 反被拦、其余照常转发）。

## 按症状分流

先区分“关联未生效”与“已生效但类型/名单方向错配”，再决定纠正路径；不要一见放行异常就断定创建失败，或盲目重建、扩大变更。

| 症状 | 最可能原因 | 下一步 |
|------|-----------|--------|
| 想只放行指定 IP，结果这些 IP 被拦、其余流量照常转发 | 类型配反成 `black`，名单里放的是想放行的 IP | 按替换路径改为 `white`，确认该 IP 在策略组内 |
| 想拦截指定 IP，结果只有这些 IP 能访问、其余全被拦 | 类型配反成 `white`，名单里放的是想拦截的 IP | 按替换路径改为 `black`，确认该 IP 在策略组内 |
| 关联后全部请求仍被转发，无任何限制 | 空组（含对象 IP 写进未被选中的策略组）、`black` 名单未命中真实来源、关联未生效、策略组 IP 版本与加速 IP 不匹配，或测试来源都在当前放行范围内 | 先查空组与类型方向，再查关联生效；确认测试覆盖目标与非目标来源 |
| 类型正确但放行范围仍不对 | 名单方向/内容错配：组内条目不是想放行/拦截的对象 | 核对策略组条目与真实出口 IP，经授权修正条目 |

“已生效但错配”呈系统性相反模式（目标被拦/其余放行，或仅目标放行/其余被拦）：组非空且来源命中名单时，类型配反只会放行相反的一侧，不会表现为全量放行；“关联未生效”在非空组下呈无限制。空组同样呈无限制，故无限制时先查空组与类型方向，而非直接断定未生效或创建失败。仅凭少量样本全部转发不能断定未生效：先确认测试来源是否命中名单、是否覆盖应拦与应放两类来源。

### 全部请求仍被转发时的核对顺序

1. **空组**：用 [`GetAcl`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-getacl) 逐个所选策略组（最多两项）核对 `AclEntries` 是否已添加 IP 地址或地址段；为空时按上文官方空组行为判断，这是定义行为，不是创建失败。
2. **类型与名单方向**：用 [`DescribeListener`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-describelistener) 核对目标监听当前生效的 `AclType` 与 `RelatedAcls`，再按 `GetAcl` 的组内条目核对作用对象是否匹配意图——想拦却选 `white`、想放行却选 `black`，或把对象 IP 放错策略组。
3. **关联是否生效**：以 `DescribeListener` 返回的 `State` 与 `RelatedAcls` 判断关联是否真正创建、监听是否仍在变更中，并核对 `ListenerId` 指向预期监听；模板值与本资源输出不能替代现状查询。两个接口的必填输入与返回字段见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。
4. **来源 IP 是否命中**：核对客户端真实出口 IP 与名单条目一致，NAT、代理或多出口会使实际来源不同于预期；HTTP/HTTPS 取真实客户端 IP 见[场景专题](knowledge://clouds/aliyun/products/ga/scenario-security-operations.md)。
5. **IP 版本是否匹配**：策略组 IP 版本须与加速 IP 版本一致才生效——加速 IP 为 IPv4 时仅 IPv4 策略组生效、IPv6 时仅 IPv6 策略组生效，双栈时两者均生效；只关联了与加速 IP 不同版本的策略组时该组不生效，表现为全量转发。一个监听最多关联一个 IPv4 与一个 IPv6 策略组，对应 `AclIds` 最多两项。见[访问控制用户指南](https://help.aliyun.com/zh/ga/user-guide/access-control)。

查询失败、查询为空与资源不存在是不同结论；临时故障按[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)的边界重试指定查询，不重复提交同一模板代替排查。

## 核对绑定与生效类型

- 放行行为异常或创建报取值/类型错误时，先核对 `AclType` 的引用目标是否真承载 `white`/`black`，而非启用条件或其他资源的输入；`AclIds` 是否为策略组 ID 列表而非 IP 列表、监听 ID 或实例 ID。逐项绑定与参数纪律见[迁移专题](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)。
- 确认当前生效类型用只读查询，不能用 `Fn::GetAtt` 取 `AclType`：该创建型资源可用返回属性仅 `AclIds` 与 `ListenerId`。`DescribeListener`、`GetAcl` 是只读查询，返回字段与创建型资源不同，分别按各自文档核对，不互相套用；输出边界见[迁移专题](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)。

## 按不可更新约束纠正

`AclType`、`AclIds`、`ListenerId` 三项必填且不允许更新，配反类型不能原地修改：

1. **类型配反**：走替换路径——先确认本次授权允许替换关联，再经当前 ROS 支持的变更预览确认替换/重建行为，按已验证路径解除旧关联并新建正确类型的关联；评估切换期间放行范围变化、空组风险、业务中断与回退。不顺带改监听或策略组。
   - **复用同一策略组翻转类型时先重排条目**：`white` 放行组内全部条目、`black` 拦截组内全部条目，条目含义随类型翻转。原黑名单组直接改配 `white`，组内原本要拦的 IP 会反被放行；原白名单组改配 `black`，组内合法客户端 IP 会反被拦、其余流量全部放行。替换前按新意图经授权重排条目，或改选正确策略组（`AclIds` 不可更新，改选同样走替换路径），不要只换类型而复用旧名单。
   - **切到 `white` 前先过名单门槛**：官方提示白名单一旦设置就只有名单内 IP 能访问监听，替换生效前须确认所选策略组非空、且已含真实客户端出口 IP（办公网、NAT、多出口逐一核对）；组非空但缺这些 IP 时，新关联生效即拦掉其余全部业务流量。该门槛在替换前核对，不靠切换后补救；空组行为沿用迁移专题。
   - **异步与并发边界**：官方 [`AssociateAclsWithListener`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-associateaclswithlistener) 与 [`DissociateAclsFromListener`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-dissociateaclsfromlistener) 均为异步接口；同一 GA 实例内不支持并发执行关联操作，也不支持并发执行解绑操作。`updating`/`active` 是**监听**状态而非 GA 实例状态：按接口说明用 `DescribeListener` 查询，监听 `updating` 表示策略组与监听仍在关联中、此时只能执行查询操作，`active` 才表示关联完成；据此只读复查 `State` 与 `RelatedAcls`，未就绪不连续重建，也不用实例状态代替监听状态判就绪。
2. **名单内容错配**：经授权修正策略组内 IP/地址段条目（如更新办公网出口 IP、把对象 IP 移入正确策略组），三项属性不变时无需替换关联；修正后复核组内条目与放行范围。若需改选策略组，`AclIds` 同样不可更新，须走替换路径。
   - **条目在策略组上改，不在关联资源上改**：经授权用 [`AddEntriesToAcl`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-addentriestoacl) 添加、[`RemoveEntriesFromAcl`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-removeentriesfromacl) 删除既有策略组条目；`AddEntriesToAcl` 必填 `RegionId`（当前资料仅 `cn-hangzhou`）、`AclId`、`AclEntries`，一次最多 50 条。`AclId` 不变时关联三项不变，无需替换关联。
   - **模板承载策略组时先确认管理方式**：若该组由 `ALIYUN::GA::Acl` 创建，`AclEntries`（含子项 `Entry`/`EntryDescription`）与 `AddressIPVersion` 均不允许更新，改条目会替换策略组并产生新 `AclId`，连带触发 `AclIds` 不可更新的关联替换。只获授权改名单时优先经 API/控制台修正既有条目，不把条目修正放大成关联替换；确需替换时按上文替换路径评估授权与放行范围变化。见[ROS `ALIYUN::GA::Acl` 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-acl)。
3. **关联未生效**：核对 `ListenerId`、监听 `State` 与 `RelatedAcls`；仍在变更中时等待并只读复查，状态就绪后仍无预期关联再修复关联本身（指向正确监听、确认真正创建），不改类型或策略组语义。
4. **纠正后复核**：用 `DescribeListener` 确认监听已就绪、当前 `AclType` 与 `RelatedAcls` 已是预期值，用 `GetAcl` 确认组内条目与 `RelatedListeners`；旧关联按已验证变更路径解除或替换（避免新旧并存改变放行范围），不假定重复提交即可切换。再按意图分别验证目标 IP 与非目标 IP 的实际放行/拦截结果；仍不符时回到症状分流重新定位，不连续重建。

替换设计三步、新旧关联并存评估与既有资源保护清单见[迁移专题](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)；重复提交同一模板不能让不可更新字段生效，旧关联的解除、删除与回退是显式计划。

完整属性、约束与可运行示例见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-aclslistenerassociation)。
