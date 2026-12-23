# 创建 DataWorks 通用资源组

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。本页适用于首次用 ROS 新建 `ALIYUN::DataWorks::ResourceGroup`、并在 `PrePaid`（包年包月）与 `PostPaid`（按量付费）之间定稿的场景；字段约束按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegroup)核对。既有资源组纳管、解绑或删栈语义不在此推断，处置前查当前资源定义与[DataWorks 产品文档](https://help.aliyun.com/zh/dataworks/)。

## 何时采用

- 目标是新建 DataWorks 通用资源组，且已确认工作空间或任务需要该资源组承载；仅创建工作空间或网络路由时不补建本资源。
- `VpcId` 与 `VSwitchId` 是默认绑定的 VPC 和交换机 ID，均必填且不可更新；本资源不创建 VPC、交换机、工作空间或阿里云资源组，传入前先确认标识有效。
- 已存在资源组且唯一标识已确认时不重复创建，按[产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)的既有资源判定处理；同栈需要绑定工作空间时，本资源先创建，`ALIYUN::DataWorks::ResourceGroupRelation` 再使用其返回 `Id`，取值与依赖见[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)。

## 付费模式与规格条件

- `PaymentType` 必填且不可更新，官方正文取值为 `PrePaid`（包年包月）与 `PostPaid`（按量付费）；不要凭同义词、业务开关或印象自造取值，完整校验以当前 schema 为准。
- `Spec` 是 Integer（外部参数用 `Number`），官方属性表把它标为可选，但约束写明“当资源组付费模式为 `PrePaid` 时，必填”，单位 CU：选择 `PrePaid` 就必须在创建前定稿规格，并同步锁定 `PaymentType`、`Spec`、`VpcId`、`VSwitchId`；`Name` 必填但允许更新，仍需创建前命名。当前 `GetResourceType` 摘要显示 `Spec` 下限为 2 CU，官方正文未列完整取值；具体范围和当前校验以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegroup)为准。
- 选择 `PostPaid` 时，该条件不推导出 `Spec` 必填；未要求时不为“补齐字段”添加规格。若输入已包含 `Spec`，先核对当前 schema 与产品侧语义，不假设其被忽略或自动生效。
- `PaymentType` 与 `Spec` 均不可栈更新：不要计划“先按量创建、再改包年并补规格”或反向切换；是否新建另一资源、替换或由产品侧另行处理未核实，不承诺云端生效结果。

## 创建前锁定项与命名

- 必填且不可更新：`PaymentType`、`VpcId`、`VSwitchId`；`PrePaid` 条件下还有 `Spec`。`VpcId` 与 `VSwitchId` 是资源组默认绑定的 VPC 与交换机 ID，不是工作空间绑定。
- 官方把 `AutoRenewEnabled`、`PaymentDurationUnit`、`PaymentDuration`、`Tags` 标为可选且不可更新；本页不推断包年包月必须设置自动续费或付费时长，调用方已给定时逐项保留。摘录中的 `Month`/`Year`、1~9、最多 20 个标签是常见示例，完整规则见资源定义。
- `Name`、`ResourceGroupId`、`Remark` 允许更新。`Name` 必填，必须以字母开头，可包含字母、数字、下划线（`_`），最多 128 个字符；`Remark` 可包含字母、中文、数字、下划线，最多 128 个字符。

## 区分三种资源组语义

- **默认 VPC/交换机绑定**：本资源的 `VpcId` 与 `VSwitchId`，创建时必填且不可更新，只表达资源组默认网络绑定，不是路由表归属。
- **阿里云资源组归属**：本资源的 `ResourceGroupId`，可选、允许更新，表示阿里云资源组 ID；它不是本资源创建返回的 DataWorks 资源组标识。
- **工作空间绑定**：由独立的 `ALIYUN::DataWorks::ResourceGroupRelation` 表达，输入为 `ProjectId` 与 DataWorks 资源组唯一标识；该资源不创建空间或资源组，字段与易错边界见[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)。
- 同栈创建时先定稿付费模式、网络与 `Spec` 条件，再把本资源 `Fn::GetAtt` 返回的 `Id` 作为绑定的 `ResourceGroupId` 输入；不要把资源组名称、阿里云资源组归属 ID、空间 ID 或路由 ID 当作绑定输入。仅输出 `Id`，不要虚构其他返回属性。

## 输入与输出排查

- 输入参数或引用报错时，逐资源核对调用方明确绑定、其余参数命名与下游引用；检查是否误把 `Project` 的 `ResourceGroupId`、Route 的 `DwResourceGroupId`、工作空间 ID 或资源组名称当作本资源输入。
- 付费或规格报错时，先回读 `PaymentType` 实际取值与 `Spec` 是否按上述分支提供；修正后重新校验，不原样重提，也不靠反复创建绕过条件必填。
- 输出或类型错误时，核对目标资源自身返回清单：本资源创建返回 `Id`；只读查询或其他 DataWorks 资源的返回属性分别核对，不互相套用，也不把输入回显当作资源返回值。
- 本资源删除、栈移除、解绑或替换后的云端结果未核实；处置前先查当前资源定义与[DataWorks 产品文档](https://help.aliyun.com/zh/dataworks/)，并用更改集审阅实际动作。
