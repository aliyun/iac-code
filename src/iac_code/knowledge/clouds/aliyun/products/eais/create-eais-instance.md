# 创建 EAIS 实例（ALIYUN::EAIS::Instance）

返回[EAIS 产品入口](knowledge://clouds/aliyun/products/eais/eais.md)。

## 何时采用

需要一个新的 EAIS 实例、为后续绑定客户端提供 GPU 加速资源时，在模板中声明 `ALIYUN::EAIS::Instance`。复用堆栈外已有实例时不要重复创建，改用[数据源查询](knowledge://clouds/aliyun/products/eais/query-existing-eais-instance.md)。

## 依赖什么

- 网络：`SecurityGroupId`、`VSwitchId` 必填（String），取值为已有安全组、交换机 ID；可由调用方 String 参数经 `Ref` 提供，也可引用同栈网络资源（如 `ALIYUN::ECS::SecurityGroup`、`ALIYUN::ECS::VSwitch`，见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)「常用资源」）；模板不默认创建这些网络资源。
- 规格：`InstanceType` 必填（String），EAIS 规格体系独立于 ECS；可取值列表未核实，写入前按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-instance)或产品文档确认，不得虚构或套用 ECS 规格。规格属库存相关参数，应参数化、不设 Default 与 AllowedValues，部署前通过可用性查询确定（见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)）。
- 参数关联：安全组 ID 参数常用 `ALIYUN::ECS::SecurityGroup::SecurityGroupId`，交换机 ID 参数常用 `ALIYUN::VPC::VSwitch::VSwitchId`；EAIS `InstanceType` 不得借用 `ALIYUN::ECS::Instance::InstanceType`，EAIS 规格与 Boolean 参数的专用 AssociationProperty 未在现有知识中核实，需要时查官方 ROS 文档确认。`AssociationProperty`、`AssociationPropertyMetadata` 位于 Parameters 下对应参数的定义内，不写在资源 Properties 中。

## 创建路径与可选能力

- `CreateWithNotebook`（Boolean，必填）决定创建路径：`true` 调用 `CreateEaiJupyter` 创建带 Notebook 的实例，`false` 调用 `CreateEai`。必须显式给出布尔值，不能写成字符串；经参数引用时参数 `Type` 用 `Boolean`。
- `PaymentType`（String，可选）：Schema `AllowedValues` 仅 `PayAsYouGo`（按量付费），写入其他取值非法。
- `InstanceName`、`ResourceGroupId`（String，可选）：实例名称与资源组 ID，按用户要求写入，不主动补可选默认值。
- `EnvironmentVar`（List，可选）：实例初始化时设置环境变量；是列表而非配置对象，列表项结构未核实，写入前查 ROS `GetResourceType`（`ResourceType=ALIYUN::EAIS::Instance`），不得凭字段名推断子字段。

## 输出（Fn::GetAtt）

可用输出属性：`ClientInstanceId`、`ClientInstanceName`、`ClientInstanceType`、`CreateTime`、`InstanceId`、`InstanceName`、`InstanceType`、`JupyterUrl`、`ResourceGroupId`、`SecurityGroupId`、`VSwitchId`、`ZoneId`。`DATASOURCE::EAIS::Instance` 的输出列表与此一致。

- `ZoneId`、`JupyterUrl` 等是输出属性，不要写入 Properties；`JupyterUrl` 的返回条件未核实，依赖它之前先查官方文档。
- 已核实的输出列表不含 `Status`；不要凭 API/SDK 响应字段推断 ROS 输出属性。
- 同栈数据源或绑定资源用 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}` 引用新建实例，该引用同时表达资源间依赖。

## 易错边界

- `CreateEai` / `CreateEaiJupyter` 的 API 参数不是 ROS 属性，属性层级以 `GetResourceType` 为准。
- `Client*` 输出存在不代表已绑定客户端；建立绑定见[绑定客户端实例](knowledge://clouds/aliyun/products/eais/attach-eais-to-client.md)。

来源：[ALIYUN::EAIS::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-instance)。
