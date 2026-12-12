# 安装集群组件

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页覆盖 `ALIYUN::CS::ClusterAddons` 的适用条件、保留与覆盖已装组件的决策、授权影响与删除边界；字段事实依据[官方 ClusterAddons 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusteraddons)与 [GetResourceType 属性摘要](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusteraddons#concept-a553898)。

## 何时采用

- 为目标集群声明式安装集群组件（addon，如 Flannel/Terway 网络插件、日志服务类组件）时，使用 `ALIYUN::CS::ClusterAddons`。目标集群可以是同栈新建的集群资源，也可以经 String 参数传入既有集群 ID；本类型不创建集群、不管理节点池，默认 `RolePolicy` 有授权副作用，见下文。
- 在既有集群上保持集群与已装组件现状、以最小变更新增组件安装时，只新增本资源声明，不改动集群资源本身，也不为此重建集群。
- 与 `ALIYUN::CS::ClusterApplication` 分工不同：后者把 Kubernetes YAML 清单部署为集群内的应用，本类型安装和管理集群组件，两者不能互相替代，见[部署容器应用](knowledge://clouds/aliyun/products/cs/cluster-application.md)；只保存编排模板资产用 `ALIYUN::ACK::Template`，见[管理 Kubernetes 编排模板](knowledge://clouds/aliyun/products/cs/kubernetes-template.md)。
- 随集群创建一次性确定的初始组件写在托管集群自身的 `Addons` 列表，见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)（边缘托管版的初始组件决策见[创建边缘托管版集群](knowledge://clouds/aliyun/products/cs/edge-cluster-creation.md)）；集群建成后新增组件或调整组件配置用本类型，其 `Addons` 允许更新。两处 `Addons` 属不同资源的 schema，约束分别核对，不互相套用。
- 已知集群 ID 直接经参数引用，不重复创建集群；按名称、类型等条件定位集群用列表查询，需要读取集群详情输出时用单集群详情查询，见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。

## 依赖与建栈前定案

- `ClusterId` 必填（String）且不可更新：目标集群须在建栈前定案，更换集群不能靠栈更新完成；确需更换时另行规划资源重建，并先按下文删除边界评估创建阶段所装组件的卸载影响。用 `Ref` 引用同栈集群资源或 `Fn::GetAtt` 取其 `ClusterId` 时形成隐式依赖，安装发生在集群创建之后；既有集群 ID 经参数传入时集群在模板外，不能对其写 `DependsOn`。
- `Addons` 必填（List）、允许更新，官方摘要标注长度上限 10。列表项：`Name` 必填（组件名称，不可更新）；`Config` 可选、为字符串且允许更新，空配置写 `""`，不要写成 YAML/JSON 对象；`Version` 可选、不可更新，更换组件名或版本不能按原地更新预期处理，未指定版本时的默认行为以官方文档为准，不臆造版本号。
- 组件名称、可用版本与配置格式以官方文档和目标集群为准，选择与集群形态和网络模式兼容的组件；摘录只给出部分组件类别，不据此推断完整组件清单或取值白名单。
- 组件列表由调用方整体提供时可经 `Json` 参数传入并在 `Addons` 处引用；含敏感信息的组件配置经参数传入（可用 `NoEcho` 遮蔽），不硬编码进模板明文。
- 在既有栈上做最小变更时只改动目标组件声明本身：例如把 `Addons` 的引用切换到另一个已有 `Json` 参数，仅替换该属性表达式，其余资源、参数、条件与输出保持不变。`Addons` 允许更新，这类变更按栈更新处理，不因未改动的 `ClusterId` 触发重建；若新列表改变了组件的 `Name` 或 `Version`，按列表项更新限制处理，不要假定必然原地更新。

## 保留还是覆盖已装组件

- `InstalledIgnore` 与 `OverrideExisting` 均为 Boolean、可选、不可更新，默认均为 `false`，官方约束明确两者不能同时使用；保留策略须在建栈前定案，栈更新不能切换。
- 集群已装有组件、要求保持已装组件及其配置不变、只补齐缺失组件时，显式设 `InstalledIgnore: true`：创建阶段只安装尚未安装的组件，已装组件及其配置保持不动。这是对既有集群的最小变更选择。
- 确需以新配置覆盖已装组件的配置时，才设 `OverrideExisting: true`：创建阶段已存在的组件被覆盖配置，不存在的组件被安装。覆盖会改变既有组件的运行配置，仅在明确要求覆盖并确认影响范围后选用，不要在补装场景默认开启。
- 两者均保持默认 `false` 时遇到已安装组件的具体行为，现有摘录未展开；不推断报错或跳过语义，需要确定的忽略或覆盖语义时显式声明对应开关，并核对官方属性定义。
- 删除边界：官方文档在两个开关的说明中均明确，删除时仅卸载创建阶段安装的组件；建栈前集群中已存在的组件不随删栈被卸载。删栈前评估创建阶段新装组件的卸载影响，不要把删栈当作集群组件的整体清理手段。对 `OverrideExisting=true` 覆盖过配置的既有组件，官方删除语义未承诺恢复原配置，不要把删栈当作配置回滚，接管前先记录现有配置。

## 授权影响

- `RolePolicy` 可选、允许更新，官方取值 `EnsureAdminRoleAndBinding`（默认）/ `None`。默认值会自动创建名为 `ros:application-admin:${user-id}`、具管理员权限的角色并绑定到当前用户，这是真实的授权变更，建栈前须评估。不希望该行为时显式写 `None`（不执行任何操作），并先确认部署身份已具备安装组件所需权限；部署前检查当前用户角色关联的策略。
- 该自动授权与 `ALIYUN::CS::GrantPermissions` 的显式集群授权职责不同，不能互相替代，见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。

## 就绪等待与校验

- `ValidationMode` 可选、不可更新，官方取值 `Basic` / `Strict`：`Basic` 做基本验证（如集群是否存在）；`Strict` 在基本验证之外还验证 `WaitUntil` 的合法性。配置了 `WaitUntil` 且希望在部署前暴露其配置错误时选 `Strict`。
- `WaitUntil`（List，可选，允许更新，官方摘要标注长度 1~5）：开始创建或更新后等待直到所有条件满足。条件项必填 `Kind`（Kubernetes 资源类型）、`Name`（资源名称）、`Operator`（将值与 JsonPath 表达式结果比较的操作符）；可选 `ApiVersion`、`FirstMatch`（默认 `false`，为 `true` 时只取 JsonPath 过滤结果中的第一个匹配）、`JsonPath`（过滤输出的 Json 路径表达式）、`Namespace`（资源所在命名空间）。`Operator` 完整取值与其余细节在摘录中被截断，以官方 WaitUntil 属性定义为准，不据摘录推断完整枚举。

## 输出与易错边界

- 官方可用输出属性为 `ClusterId` 与 `WaitUntilData`。用 `Fn::GetAtt` 取 `ClusterId`，把安装目标集群 ID 传给后续输出或引用方；`WaitUntilData` 的内部结构以官方资源文档为准，不要对官方未列出的属性使用 `Fn::GetAtt`。
- 按环境或模式只在部分场景安装时，为本资源与引用其属性的输出声明同一 ROS `Condition`：条件不成立时不安装、不输出；条件成立时 `Addons`、`ClusterId` 必填要求不变。条件定义与语法见[ROS Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)。
- 保留已装组件、只装缺失组件的最小局部片段（参数由调用方提供，完整模板与可运行示例见官方文档）：

```json
"Properties": {
  "ClusterId": {"Ref": "ClusterIdParam"},
  "InstalledIgnore": true,
  "Addons": {"Ref": "AddonsParam"}
}
```

- 常见错误：同时设置 `InstalledIgnore: true` 与 `OverrideExisting: true` 违反互斥约束；把 `Config` 写成对象而不是字符串；期望通过栈更新更换 `ClusterId`、切换保留策略或改列表项 `Name`/`Version`（均不可更新）；把组件安装误写成 `ALIYUN::CS::ClusterApplication` 的 YAML 部署。
- 本类型不创建集群；`ClusterId` 指向不存在的集群会失败，`Basic` 验证即包含集群存在性检查。模板静态校验通过不代表组件已安装或配置已生效；实际安装结果、组件与集群版本及网络模式的兼容性、执行权限在资源栈执行后结合真实环境确认，就绪条件用 `WaitUntil` 表达。
- 属性完整定义、组件配置与可运行示例见[官方 ClusterAddons 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusteraddons)；字段缺口与资料冲突的处理见[字段核对与资料查询](knowledge://clouds/aliyun/products/cs/schema-lookup.md)。

官方依据：[ClusterAddons 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusteraddons)、[GetResourceType 属性摘要](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusteraddons#concept-a553898)、[ACK 产品文档](https://help.aliyun.com/zh/ack/)。
