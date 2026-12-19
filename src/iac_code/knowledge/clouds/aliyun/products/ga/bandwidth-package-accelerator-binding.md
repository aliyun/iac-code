# 基础带宽包与实例绑定条件与排查

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。本页处理 `ALIYUN::GA::BandwidthPackageAcceleratorAddition` 的绑定前提、既有绑定迁入、更换带宽包或实例的替换评估与失败排查。

**按需读取**：仅新建绑定且两项 ID 已确认时，读本页与[IaC 资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)即可；创建绑定只依赖带宽包与实例两项 ID，无需先读终端节点组、监听或访问安全专题（解绑前提另见下文）。两项 ID 未确认、涉及既有绑定、迁移、换 ID 或状态查询时，再读[运行时可用性查询](knowledge://clouds/aliyun/products/ga/availability.md)；涉及解绑前清理加速地域/终端节点组或分配带宽时，再读[加速地域配置约束与排查](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)。本页只新建绑定时读“何时采用与依赖”“两项 ID 的来源与易混点”两节即可，迁入、换 ID、解绑前提与失败排查再读后续章节。

**查询顺序**：生成/变更前按资源定位页核对当前 Schema；失败排查先核 ID 归属与现有绑定，再查 Schema。本页已按官方资源页核对必填、类型、不可更新与返回属性，不必重复抓取同一官方资源页；未覆盖的通用 ROS 语法或事实再查官方资料。Schema 未暴露或临时失败按资源定位页处理。

## 何时采用与依赖

- 本资源只建立“带宽包 ↔ GA 实例”的绑定关联（包年包月实例绑定的是基础带宽包），不创建带宽包，也不创建 GA 实例，不是只读查询。创建带宽包用 `ALIYUN::GA::BandwidthPackage`，创建实例用 `ALIYUN::GA::Accelerator`；同栈创建时两个 ID 引用同栈对应资源，复用已有资源时取自用户确认或真实查询结果。
- [包年包月计费文档](https://help.aliyun.com/zh/ga/billing-of-bandwidth-plans/)说明：包年包月实例需购买并绑定基础带宽包来结算带宽费，且绑定后才能为实例添加加速地域并分配加速带宽；按量付费 + 智能路由（CDT）无需基础带宽包。官方 ROS 资源页未限定实例类型，其他实例/付费组合按计费文档与当前 API 核对，不把标准型包年包月结论推广为资源硬限制。
- 与基础型 `ALIYUN::GA::BasicAcceleratorIpEndpointRelation`（加速 IP ↔ 终端节点）绑定对象不同，资源链与属性不能互相套用。
- 静态约束来自[ROS `ALIYUN::GA::BandwidthPackageAcceleratorAddition` 官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-bandwidthpackageacceleratoraddition)：`BandwidthPackageId`、`AcceleratorId` 均为必填 `String`，均不允许更新；`Fn::GetAtt` 只返回 `BandwidthPackageId` 与 `AcceleratorId`，没有关联记录 ID、带宽或状态类输出。该资源页的属性表也只有这两项：绑定资源上不存在带宽、规格、付费或状态字段，带宽规格与付费方式属于带宽包和实例自身的资源，不写进绑定资源。完整属性与可运行示例以该资源页为准。

## 两项 ID 的来源与易混点

- `BandwidthPackageId` 填目标带宽包 ID（包年包月实例绑定基础带宽包），来源为用户确认、`ListBandwidthPackages`/`DescribeBandwidthPackage` 真实查询，或同栈 `ALIYUN::GA::BandwidthPackage` 的引用；不能填 GA 实例 ID、加速地域/IpSet ID、监听 ID、带宽数值或流程开关。
- `AcceleratorId` 填目标 GA 实例 ID，来源为用户确认、`DescribeAccelerator` 真实查询，或同栈 `ALIYUN::GA::Accelerator` 的引用；不能填带宽包 ID、监听 ID、终端节点组 ID 或基础型加速 IP ID。
- 两项都是 ID 字符串，形状相近，最容易互相填反、填成同一个 ID，或误接另一资源的输入；来源冲突或缺证据时先澄清或查询，不用猜测值、相邻资源 ID 或流程开关补齐。
- 逐项沿用调用方明确指定的参数名与 `Ref`/`Fn::GetAtt` 绑定；业务属性只承载对应 ID，不接到流程开关参数上，也不因参数名相近改接另一资源的输入。参数类型映射与其余参数字段纪律见[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)，本页不重复。
- 本资源是创建型绑定，需要绑定结果时用 `Fn::GetAtt` 读取上述两个返回属性，不用输入参数、`Ref` 资源自身或只读查询响应冒充资源输出；创建与只读查询各自支持的返回属性分别按对应文档核对。
- 绑定按调用方条件启用时，引用其 `Fn::GetAtt` 的输出使用同一有效条件，避免资源未启用而输出仍求值；只调整启用分支时沿用调用方既有条件，不把资源与输出挂到相反分支。

## 核对 ID 归属与现有绑定

- 包侧：[`DescribeBandwidthPackage`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-describebandwidthpackage) 必填 `RegionId`（当前资料仅列 `cn-hangzhou`）与 `BandwidthPackageId`，返回 `Accelerators`（已绑定实例 ID 数组）、`State`、`Bandwidth`、`BandwidthType`、`ChargeType`。
- 实例侧：[`DescribeAccelerator`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-describeaccelerator) 必填 `RegionId`（当前资料仅列 `cn-hangzhou`）与 `AcceleratorId`，返回 `BasicBandwidthPackage`（`InstanceId`/`Bandwidth`/`BandwidthType`）、`State`、`InstanceChargeType`、`BandwidthBillingType`，据此确认实例当前绑定的包与付费模式。
- 列举：[`ListBandwidthPackages`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listbandwidthpackages) 必填 `RegionId`（当前资料仅列 `cn-hangzhou`），按 `PageNumber`/`PageSize` 翻页取全；返回 `BandwidthPackages` 列表，每项含 `Accelerators` 等字段。
- 两侧对照才能确认“谁绑了谁”；`Accelerators` 是数组，不据单条结果假定带宽包与实例一对一独占，也不虚构绑定数量上限。查询为空、资源不存在、无权限与接口临时失败是不同结论，不能互相替代。

## 新建、迁入与换 ID 的替换评估

- **新建绑定**：云端尚无该绑定或已获授权新建时采用；确认两个 ID 真实且分属目标带宽包与实例。
- **既有绑定迁入**：先逐项记录现状——目标 `AcceleratorId`、候选 `BandwidthPackageId`、实例侧 `BasicBandwidthPackage.InstanceId`、包侧 `Accelerators` 与下游引用方，区分“云端已有绑定”与“待新建绑定”。导入接管仅在实际验证既有绑定与模板目标一致、且本次授权覆盖该带宽包、实例和绑定关系后采用；迁移不默认导入接管，也不假定模板提交后自动接管或自动去重。未验证导入时按新建绑定评估重复创建、冲突与影响，并准备回退。
- **换 ID 按替换评估**：两项 ID 均不允许更新，更换带宽包或实例不是原地修改。先比较原配置与目标配置，再按当前 ROS 替换路径评估旧绑定解除与新绑定创建的先后顺序、加速入口与流量切换、下游引用与业务中断，并确认回退方案；重复提交同一模板不能让不可更新字段生效。仅调整绑定时不顺带修改带宽包规格或实例其他配置，确需调整另列授权范围单独评估。
- **解绑前提会阻断替换**：[`BandwidthPackageRemoveAccelerator`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-bandwidthpackageremoveaccelerator) 要求解绑前实例下不存在加速地域和终端节点组，需先通过 `DeleteIpSet`/`DeleteIpSets`、`DeleteEndpointGroup`/`DeleteEndpointGroups`/`DeleteCustomRoutingEndpointGroups` 删除；不支持同一实例并发解绑，解绑经 `unbinding` 到 `active`。跨境带宽包在解绑后终端节点组地域不受支持时同样失败（`BandwidthPackageCannotUnbind.EndpointGroup`）。计费文档的控制台口径另要求未配置加速区域和监听。因此对已配置加速地域与终端节点组的实例，直接替换绑定资源可能失败：先按[加速地域专题](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)评估地域与终端节点组的清理顺序、入口变化和回退，再决定变更窗口。
- **换包的另一条路径**：[`ReplaceBandwidthPackage`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-replacebandwidthpackage) 仅支持标准型实例，必填 `RegionId`、`BandwidthPackageId`（替换后的新包）与 `TargetBandwidthPackageId`（待替换的旧包），`AcceleratorId` 可选，两个包 ID 方向不能填反；接口异步（实例 `configuring` → `active`），同一实例不支持并发替换。计费文档要求新包带宽不小于加速地域已分配的带宽总额，并说明替换不中断转发流量。它与 ROS 资源替换是不同路径，不能据此断言 ROS 替换无中断，也不推断计费或退费效果。
- **绑定也是异步操作**：[`BandwidthPackageAddAccelerator`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-bandwidthpackageaddaccelerator) 受理后带宽包经 `binding` 到 `active`，`binding` 期间只能查询，同一 GA 实例不支持并发绑定。资源创建成功不等于绑定完成。

## 失败排查顺序

1. **先核 ID 归属与现有绑定**：确认本次目标是绑定而非创建带宽包或实例；逐项核对两个 ID 的来源、对象类型与所属，排除填反、跨实例引用与既有绑定冲突。
2. **再查当前 Schema**：用会话暴露的元数据接口核对本资源必填属性、类型、可更新性与 `Fn::GetAtt` 输出；不用另一 ROS 资源、Terraform 字段或只读 API 响应补缺。Schema 未暴露或临时失败按[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)处理。
3. **输入参数问题逐个资源核对**：核对调用方明确的绑定、其余参数的命名规则与下游引用，检查是否误用另一资源的输入（如把实例 ID 接到 `BandwidthPackageId`，或把带宽包 ID 接到 `AcceleratorId`），也不把业务属性接到流程开关。
4. **类型或输出错误核对返回属性与启用条件**：创建资源用 `Fn::GetAtt` 读 `BandwidthPackageId`、`AcceleratorId`；只读查询接口各自支持的返回属性另按当前 API 文档核对，不互相替代，也不用输入参数替代资源返回值。按条件启用时一并核对资源与输出的条件一致。
5. **按官方错误码定位前提**：`NotExist.BandwidthPackage`（包不存在）、`NotExist.BasicBandwidthPackage`（需指定基础带宽包）、`StateError.BandwidthPackage`/`StateError.Accelerator`（状态不支持）、`Exist.EndpointGroup`（解绑时仍存在终端节点组）、`BandwidthPackageCannotUnbind.EndpointGroup`（跨境包解绑后终端节点组地域不受支持）。错误码只说明当次拒绝原因，不据此推断绑定数量上限或独占规则。
6. **异步状态与结果确认**：`binding`/`unbinding`/`configuring` 期间只做查询；部署结果以变更预览和云端 `State` 确认。本地结构校验通过不等于绑定成功，“资源创建成功”也不等于“导入接管成功”或“无中断换绑完成”。

本页不虚构绑定数量上限、带宽包独占约束或计费效果；这些以官方资源页、当前 GA API 文档与售卖规则为准。
