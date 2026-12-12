# MyBase 配置变更与既有资源保护

[返回产品入口](knowledge://clouds/aliyun/products/cddc/cddc.md)

本页适用于已创建或已购的 `ALIYUN::CDDC::MyBase` 主机调整规格、网络、可用区、主机组归属、命名或续费，或纳入 ROS 模板管理。若只是新建主机，见 [MyBase 主机创建与主机组数据源查询](knowledge://clouds/aliyun/products/cddc/mybase-creation-and-datasource.md)。

本页结论针对 ROS 模板更新路径。产品控制台或 API 是否提供对应变更能力，须另查产品操作文档；官方“允许更新=否”不能反推出产品完全没有运维操作。

## 查询顺序与工具选择

| 要判断的内容 | 优先使用的工具 | 边界 |
| --- | --- | --- |
| 属性类型、必填、取值与“允许更新” | [MyBase 官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cddc-mybase) 与目标环境官方 schema | 摘录截断、版本差异或口径冲突时保留“待确认”；常见示例不是完整枚举。 |
| 本次更新会造成什么资源动作 | 更改集与资源栈事件 | 更改集不检查账号限制、不支持更新的资源或权限不足，见 [`CreateChangeSet` 限制](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)。 |
| 既有主机组 ID、网络、可用区、容量统计 | `DATASOURCE::CDDC::DedicatedHostGroup` 及其输出 | 只读查询，不修改主机组，也不返回主机迁移或订单结论。 |
| 云端主机、订单、迁移与业务状态 | MyBase 控制台、API、订单记录、资源栈事件与业务核验 | 模板内容、数据源输出和本地校验都不能替代云侧事实。 |

不要用旧模板、样例或执行日志代替官方 schema、属性表、产品操作文档、更改集或云侧事实。

## 决策路径

1. **可原位更新**：官方标“允许更新=是”，且更改集显示为可接受的修改操作。此时可按原资源逻辑 ID 更新模板，执行后仍核对云端状态与业务影响。
2. **需新建后迁移**：官方标“允许更新=否”。不要假设修改模板能原位生效；先保护既有主机，再按目标配置新建主机或启用官方替换更新，完成业务迁移与核对后才处置旧资源。
3. **待确认**：属性未在当前资料覆盖、官方正文与 schema 冲突、版本不明，或变更可能属于续费、改名、资源组移动等产品操作。先查官方 schema、产品操作文档和更改集；未确认前不要执行删除、替换或迁移。

同时修改多个不可更新属性时，把它们作为一个“新建后迁移”方案整体评估，不要逐个属性试错。

## 官方不可更新的配置面

[官方 MyBase 属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cddc-mybase) 当前列出 25 个属性，每一项均标为“允许更新=否”；下述分组覆盖该页面当前列出的全部字段。官方 schema 或页面随版本变化时，逐项结论仍以官方属性表为准，未在目标资料中出现的字段不推断为可更新：

- **规格与引擎**：`ECSClassList`、`Engine`。二者决定主机形态，目标值变化通常需新建后迁移；`Engine` 取值口径先查目标 schema。
- **网络、安全与可用区**：`VpcId`、`VSwitchId`、`SecurityGroupId`、`ZoneId`。网络位置或安全组变化不按原位更新处理；新建后迁移前先确认目标网络组合。
- **主机组归属与命名**：`DedicatedHostGroupId`、`DedicatedHostGroupDescription`、`EcsHostName`、`EcsInstanceName`、`EcsUniqueSuffix`。归属变化需新建后迁移；既有主机命名是否可由产品操作修改，查产品资料确认。
- **订购与续费**：`PayType`、`Period`、`PeriodType`、`AutoRenew`。`PayType` 当前仅支持 `PrePaid`，不能通过改模板切换付费方式；既有主机的续期、自动续费或退订按产品订单能力核实。
- **镜像、登录、公网与初始化**：`ImageId`、`KeyPairName`、`OsPassword`、`PasswordInherit`、`InternetChargeType`、`InternetMaxBandwidthOut`、`EcsDeploymentSetId`、`ResourceGroupId`、`UserData`、`UserDataInBase64`。这些字段变化不按原位更新处理；是否可由产品操作完成，逐项查官方资料。

对照：[DATASOURCE::CDDC::DedicatedHostGroup 官方属性表](https://help.aliyun.com/zh/ros/developer-reference/datasource-cddc-dedicatedhostgroup) 将 `DedicatedHostGroupId` 与 `RefreshOptions` 标为“允许更新=是”，但它们只改变查询或刷新行为，不修改云端主机或主机组。

## 变更前保护

- **记录事实基线**：记录既有主机物理 ID、`InstanceIds`、`OrderIds`、`DedicatedHostGroupId`、VPC、交换机与可用区；主机组可记录 `HostNumber`、`InstanceNumber` 等输出或控制台事实。后续核对依赖这份基线。
- **删除保留**：对仍由资源栈管理的既有 MyBase 主机，在删除、移动或替换评估前，把资源级 `DeletionPolicy` 设为 `Retain`。该字段与 `Type`、`Properties` 同级，不能写入 `Properties`；按官方 [ROS 资源策略](https://help.aliyun.com/zh/ros/user-guide/resources)，`Retain` 表示从资源栈移除资源或删除资源栈时保留资源本身，`Delete` 表示删除资源。适用前提是资源已在模板中声明并由资源栈管理；未纳管资源不能靠模板策略获得保护。
- **保护时机**：策略必须在删除或替换发生前写入模板并完成有效更新；它不能追溯恢复已删除资源，也不是权限控制，更不会把“允许更新=否”变成“是”。
- **防误更新**：可用官方[资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)对既有逻辑 ID 设置拒绝更新保护。策略只在资源栈更新过程中生效，更新受保护资源仍需按官方流程使用临时覆盖策略；它不是 RAM 授权或迁移方案。
- **预览动作**：修改模板前先创建[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)，逐项查看资源动作、参数差异和替换计划；确认后才执行。
- **主机组保护**：`DATASOURCE::CDDC::DedicatedHostGroup` 只读，删除数据源不删除真实主机组。若主机组由另一个资源栈管理，应在该栈上另行评估删除或替换保护，不能把数据源当作保护策略。

## 迁移与迁入路径

- **新建后迁移**：用新逻辑 ID 或新栈声明目标配置；新旧资源并存且均设置 `Retain`。等待新主机创建、业务迁移、状态与订单核对完成后再按业务决策处置旧资源，不要在同一变更中直接删除旧主机。
- **替换更新**：若采用官方[替换更新](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)流程，旧资源会删除后重建，物理 ID 变化，并可能产生新订单。执行前用更改集确认动作并准备回滚方案。
- **导入或跨栈移动**：按官方[仅移除并保留](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)、[跨栈移动](https://help.aliyun.com/zh/ros/user-guide/move-a-resource-between-stacks)与[导入现有资源](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)流程操作。导入模板需包含待导入资源并设置 `DeletionPolicy`，同时提供官方要求的资源标识符属性与值；是否支持导入与偏差检测以[官方支持列表](https://help.aliyun.com/en/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)为准，未核实前不要假定 `ALIYUN::CDDC::MyBase` 支持。
- **不支持导入时的处置**：不要声明一个取值相同的 `ALIYUN::CDDC::MyBase` 来“接管”既有主机；该类型的用途是创建专有版主机，会新建并下单。让 ROS 只管理新建资源，既有资源用参数、输出或外部记录引用。
- **产品操作已完成后的模板**：不要为了“同步模板”反向执行一次替换；按导入后的真实状态或外部记录核对，并保持保护策略与业务决策一致。

## 变更后核实与重试边界

1. 查看更改集或资源栈事件，确认动作是预期的修改、创建、替换或删除，核对旧资源是否仍被保留、新资源物理 ID 是否变化。
2. 核对云侧主机清单、主机组归属、规格、网络与可用区；`HostNumber`、`InstanceNumber` 可作为主机组核对线索，具体统计口径以数据源定义为准。
3. 核对新资源 `InstanceIds`、`OrderIds` 与订单、计费记录，避免把重复购买误认为迁移成功。
4. 确认数据库业务迁移、连接切换和回滚方案可用，且旧主机不再承载依赖后，才移除临时保护或处置旧资源。移除保护本身也应再次预览。
5. 执行失败时，先保存更改集、资源栈事件与错误原文，再区分问题类别：本地语法或引用错误修正后重新校验；云侧失败先核对资源状态、账号限制、权限、配额、资源更新支持与回滚状态。修正后创建新的更改集并再次预览，不要未定位原因就重复执行删除、替换或导入。
6. 只有确认失败原因可重试、云侧状态稳定且新预览动作仍符合预期时才重试；重试后仍须回到第 1–4 步核对。不要把语法校验通过或输出非空当作云端结果。

JSON 解析、结构检查或模板校验只能证明模板语法与已知属性约束合法，不能证明云端已经原位更新、执行替换、保留旧资源、生成订单或完成迁移。这些结论必须来自更改集、资源栈事件、MyBase 控制台或 API、订单与迁移记录；未查看前不得宣称成功。

## 变更场景片段

下例演示“旧资源保留、新逻辑 ID 新建目标配置”的过渡写法，不同于创建页的数据源依赖示例。它省略必填属性；实际模板必须保留旧资源原有完整属性，补齐新资源全部必填属性，并逐字使用用户指定的逻辑 ID 与参数名。`Retain` 是常见保留取值示例，执行前须按官方模板语法与资源策略核实：

```json
{
  "Resources": {
    "<既有MyBase逻辑ID>": {
      "Type": "ALIYUN::CDDC::MyBase",
      "DeletionPolicy": "Retain",
      "Properties": {
        "DedicatedHostGroupId": {"Ref": "<既有主机组ID参数名>"},
        "ZoneId": "<旧可用区占位符>"
      }
    },
    "<新建MyBase逻辑ID>": {
      "Type": "ALIYUN::CDDC::MyBase",
      "DeletionPolicy": "Retain",
      "Properties": {
        "DedicatedHostGroupId": {"Ref": "<目标主机组ID参数名>"},
        "ZoneId": {"Ref": "<目标可用区参数名>"}
      }
    }
  }
}
```

该片段不表示迁移已完成。业务切换、数据同步、订单核对和旧资源释放都需要产品侧操作与云侧状态确认。

## 官方来源

- `ALIYUN::CDDC::MyBase` 属性与“允许更新”：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-cddc-mybase>
- `DATASOURCE::CDDC::DedicatedHostGroup`：<https://help.aliyun.com/zh/ros/developer-reference/datasource-cddc-dedicatedhostgroup>
- 删除保留、更改集、替换更新、资源栈策略与导入支持范围：见正文对应官方链接。
