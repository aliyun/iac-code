# 为既有集群安装与更新组件

返回主入口：[容器服务 Kubernetes 版（CS / ACK）](knowledge://clouds/aliyun/products/cs/cs.md)。

## 何时采用

- 集群已经存在，需要由栈统一安装、更新或配置集群组件时，用 `ALIYUN::CS::ClusterAddons`。它只管理组件，不创建集群、不管理节点计算，也不是只读查询。
- 建集群时就要确定网络插件（`flannel` / `terway-eniip`）：在集群资源的 `Addons` 中选择，见[托管集群与节点池配置](knowledge://clouds/aliyun/products/cs/managed-cluster-nodepool.md)。集群建成后再安装或调整组件才用 `ClusterAddons`，两者不互相替代。
- 只读取既有集群的节点池信息用 `DATASOURCE::CS::ClusterNodePools`，见[查询既有集群的节点池](knowledge://clouds/aliyun/products/cs/nodepool-query.md)。
- 组件项必须与目标集群的网络模式、版本兼容；组件名与可用版本以官方组件清单和[ClusterAddons 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusteraddons)为准，不凭组件名推断兼容性。

以下约束依据 [ClusterAddons 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusteraddons)；属性路径相对资源 `Properties`。

## 目标集群：复用既有还是同栈创建

`ClusterId`（String）必填且**不可更新**：组件必须落在一个已存在的集群上；换目标集群等于更换资源，不能靠栈更新把组件迁到另一个集群。

- 复用既有集群：`ClusterId` 用 `Ref` 绑定调用方提供的集群 ID 参数；模板不新建集群、VPC、交换机，也不硬编码集群 ID。
- 同栈创建集群：`ClusterId` 用 `Fn::GetAtt` 取本模板已声明集群资源（ASK、托管等）的 `ClusterId`，由此建立组件对集群的依赖；即使集群同栈创建，`ClusterId` 也要显式引用，不能省略。
- 两种来源按场景二选一，且必须显式写出绑定；不要为同一用途同时保留既有集群参数与新建集群输出，也不要省略 `ClusterId` 期望服务自行选择集群。

最短局部片段（占位符，非完整模板）：

```json
{"ClusterId": {"Ref": "<调用方指定的既有集群ID参数名>"}}
{"ClusterId": {"Fn::GetAtt": ["<集群资源逻辑ID>", "ClusterId"]}}
```

## 属性名与参数名：显式绑定优先

属性名（`ClusterId`、`Addons`）是 `Properties` 下的键，由 schema 固定；参数名是 `Parameters` 下的键，由调用方决定；资源逻辑 ID 是第三套名字。三者不能混用，属性名不能直接当参数名引用。按以下顺序定名后再落值：

1. **先定逻辑 ID：取声明句主语。** 调用方资源声明句形如「〈主语〉对应／为／使用 CS 产品的〈资源〉（由栈创建或配置，不能只查询）」：句左的〈主语〉就是逻辑 ID，原样声明在 `Resources` 下；句右「CS 产品的〈资源〉」是类型指代，可能只写简称（如 `ClusterAddons`）而非完整 `ALIYUN::CS::ClusterAddons`，只用于确定 `Type`，**不是资源名，也不是默认参数前缀**。主语即使是普通英文词（含「导出／交付／部署」语义的词）也仍是逻辑 ID，不能因「像普通名词」而降格为动作描述，更不能改用句右的类型简称。下游 `Ref`/`Fn::GetAtt`、条件挂接与输出引用一律指向该主语。通用识别规则见[引用既有资源与参数选择器](knowledge://clouds/aliyun/products/cs/existing-resource-reference.md)。
2. **调用方已显式命名的输入：原样绑定。** 典型是既有集群 ID 参数与控制部署的开关参数：按调用方给出的名字声明参数，并显式 `Ref` 到对应位置——资源输入绑定对应属性，控制部署的开关参数用于条件表达式（不是资源属性）；**不要再为同一用途生成默认命名的重复参数**，否则调用方传入的参数被闲置，组件读到的是另一个空输入。已命名输入不参与默认命名。
3. **仅其余未命名输入用默认命名。** 按调用方模板规范（如「逻辑 ID 拼接属性原名」，前缀取第 1 步的主语），同一用途只生成一个参数；类型遵循资源定义，`Addons` 为对象列表，用 Json 参数整体承载并整体 `Ref`，承载敏感配置的 Json 参数开启 `NoEcho` 防回显。产品资料只给属性名、类型、约束与输出，不含调用方命名约定；约定原样执行，不自创命名，也不必为此检索产品资料。
4. **参数定义只写被要求的字段**：必填靠不写 `Default` 表达；`Required` 仅影响控制台前端显示、不参与校验，未被要求就不写。字段取舍与官方来源见[引用既有资源与参数选择器](knowledge://clouds/aliyun/products/cs/existing-resource-reference.md)。
5. **逐项回读**：参数集合＝调用方命名参数＋其余输入的默认参数，无同用途重复；每个必填属性有绑定目标，每个声明的参数都在属性、条件或输出中被引用（只被条件引用也算已使用），逻辑 ID 与调用方声明句一致，下游引用没有误用另一资源的输入。核对以实际写出的模板文件为准：发现多余字段或错误绑定先改写文件再回读确认，不能把“打算修改”当作已生效。

`Addons` 为组件对象列表（必填、可更新，schema 限制最多 10 项，超出需拆分资源或分批安装）：

- 列表项 `Name` 必填、String、不可更新：换组件名就是换组件项，不能原地改名。
- `Config` 为 String 且可更新；空配置写 `""`，不是空对象 `{}`。
- `Version` 可选、不可更新：指定版本后不能靠更新栈改版本，需按官方定义调整组件项。

## 已安装组件的处置：两个互斥开关

`InstalledIgnore` 与 `OverrideExisting` **不能同时使用**，默认均为 `false`，且都不可更新。按是否保留已装组件的配置择一：

- 保留集群中已装组件的配置、只补装尚未安装的组件：`InstalledIgnore: true`。
- 以模板为准覆盖已存在组件的配置、不存在的组件一并安装：`OverrideExisting: true`。
- 两者都保持默认 `false` 时，官方摘录未说明对已安装组件的具体处置；需要确定行为时按上面两种场景显式择一，落值前查官方定义。不要为了“显式”把两个开关都写进模板。
- 删除边界：两种取值的官方描述都说明删除时只卸载创建阶段安装的组件，集群原有的其他组件不会被卸载；不要期望删栈清理集群全部组件。

## 校验强度与等待就绪

- 只需确认集群存在等基本校验：`ValidationMode: Basic`。
- 需要等待组件关联的 Kubernetes 资源达到预期状态：`ValidationMode: Strict`，它在基本校验之外额外校验 `WaitUntil` 的合法性；此时 `WaitUntil` 必须合法，否则校验失败。
- `WaitUntil` 为列表（schema 长度 1–5），每项描述要查询的 Kubernetes 资源与比较条件，`Kind`、`Name`、`Operator` 必填；其余字段与合法组合以官方定义为准，不凭名称推断层级。
- `ValidationMode` 不可更新，`WaitUntil` 可更新；`ValidationMode` 的默认值官方摘录未给出，以官方定义为准。

## 权限影响：RolePolicy

`RolePolicy` 可更新，取值 `EnsureAdminRoleAndBinding`（默认）与 `None`：

- 默认值会自动创建一个具有管理员权限的角色（官方描述的角色名形如 `ros:application-admin:${user-id}`）并绑定到当前用户。这是会改变账号权限的选型点，不是可忽略的默认值。
- 已有授权体系或要求最小权限时选 `None`，并自行确认部署组件所需权限；官方提示部署前检查当前用户角色关联的策略。

## 输出与引用边界

- ROS 资源目录与 GetResourceType 摘要给出的可用输出属性为 `ClusterId` 与 `WaitUntilData`（[ClusterAddons 资源定义返回值部分](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusteraddons#concept-a553898)）。`ClusterId` 是组件安装目标集群的 ID。
- 输出「集群 ID」用 `Fn::GetAtt` 取该资源的 `ClusterId`；不能用 `Ref` 指向资源自身替代返回属性，也不能把输入的集群 ID 参数值当作资源返回值输出。
- `WaitUntilData` 的语义与内部结构官方摘录未展开，以官方定义为准；摘录未列出的返回属性不得凭名称推断，使用前查官方定义。
- 输出属性必须属于该资源类型：节点池数据源的 `NodePoolIds`/`NodePools`、集群资源的 `TaskId` 与访问配置等不能写到组件资源上。
- 本地锁定的资源元数据快照可能把该资源的返回属性列为空，并标注与运行时 schema 存在差异；此时以官方资源定义为准，不要因本地快照为空就改用 `Ref` 或臆造属性名。
- 输出项字段集合以官方 Outputs 语法为准，其中没有 `Export` 字段：不要因需求出现「导出／交付」字样就加导出块，该词仍可能是资源逻辑 ID 或输出名。完整字段清单与跨栈引用函数见[引用既有资源与参数选择器](knowledge://clouds/aliyun/products/cs/existing-resource-reference.md)。
- 组件资源按条件部署时，引用其输出的输出项使用同一个条件，避免输出引用未部署的资源；条件名、判断函数与操作数顺序按调用方指定原样写入（规则见[引用既有资源与参数选择器](knowledge://clouds/aliyun/products/cs/existing-resource-reference.md)），不额外添加未被要求的条件或依赖。条件只决定资源与输出是否创建，不放宽必填属性：条件成立时 `ClusterId` 与 `Addons` 仍须完整绑定。条件与函数的通用写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)（缺页时以 ROS 官方文档为准）。

最短局部片段（占位符）：

```json
{"Fn::GetAtt": ["<组件资源逻辑ID>", "ClusterId"]}
```

## 离线核对顺序

- 本页的必填性、可更新性、两个互斥开关、`ValidationMode` 与 `RolePolicy` 取值、输出属性已对照[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusteraddons)与 ROS 资源目录摘要核对。常规组件安装模板直接按本页落值，这些字段（含返回属性）无需再联网抓取同一 URL 或翻找本地 schema 快照。
- 仍需查官方定义的只有本页未覆盖的细节：组件名与可用版本清单、`Config` 的具体键值、`WaitUntil` 各项的合法组合，以及摘录未列出的返回属性。
- 查本地 ROS 元数据时按类型名 `ALIYUN::CS::ClusterAddons` 精确取键，只打印该类型的属性与返回属性；不要枚举整份资源索引或全量打印大 JSON，目标字段会被淹没。查找范围与网络故障处置见产品入口「关键约束」的查询顺序。
- 停止检索不等于停止核对：模板写出后仍按上文逐项回读绑定、参数命名、互斥开关与输出引用；无法离线确认的字段标注待核对，不臆造。

## 易错边界

- 把调用方命名的集群参数闲置、另造一个默认命名的同用途参数，是组件安装模板最常见的输入错误；先核对绑定，再核对其他属性。
- 调用方限定最小字段集合时，给参数附加未被要求的 `Description`、`Required` 等字段，与漏写必填属性一样使输入不满足约束；交付前逐个参数核对每个字段是否都被调用方要求。
- 同时设置 `InstalledIgnore` 与 `OverrideExisting` 直接违反官方约束。
- `ClusterId`、组件项 `Name`/`Version`、两个互斥开关与 `ValidationMode` 都不可更新；需要变更时按资源替换或调整组件项处理，不要期望原地更新生效。
- 组件安装不会创建集群；目标集群不存在时基本校验即失败，先确认集群与权限，再排查组件配置。
- 离线模板校验不验证组件与集群版本/网络模式的实际兼容性、账号权限或安装结果。
