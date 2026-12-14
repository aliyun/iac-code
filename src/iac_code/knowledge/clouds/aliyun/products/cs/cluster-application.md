# 把应用 YAML 发布到集群（ALIYUN::CS::ClusterApplication）

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。

`ALIYUN::CS::ClusterApplication` 把一段 Kubernetes 清单应用到指定集群，由资源栈负责新建或配置应用对象，而不是只读查询；集群本身不由它创建。典型场景是集群已存在（ID 经参数传入）或同栈新建，随后把应用发布进去。清单内容以字符串传入，常见示例是 ConfigMap 一类对象，完整清单由调用方提供。

## 依赖什么、哪些改动会触发替换

- 必填项只有 `ClusterId` 与 `YamlContent`，[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusterapplication)约束两者均为非空字符串（长度下限 1）。集群来自既有资源时用参数 `Ref` 传入，不为既有集群声明创建资源，也不对模板外资源写 `DependsOn`；同栈新建集群时 `Ref` 集群资源或 `Fn::GetAtt` 取其 `ClusterId`，引用即形成隐式依赖。
- 这两项输入由外部提供时，声明为无默认值的必填参数并逐项 `Ref` 引用，保持调用方给定的参数名与绑定，不改用其他资源的输入，也不替它们填默认值或虚构清单内容。类型按资源定义都是 `String`：`YamlContent` 虽承载结构化 YAML，参数仍按 `String` 声明，不因内容结构化改用 `Json` 或拆成对象、列表字段。
- 逻辑 ID 以调用方给本资源起的名称为准，逐字保留：`Type` 填 `ALIYUN::CS::ClusterApplication`，但类型名不是逻辑 ID。最常见的错误是把类型短名 `ClusterApplication` 直接写成逻辑 ID，再据它派生命名与引用——调用方在需求里已为本资源点名时（即使该名称看起来像输出名或动作词），必须改用点名的名称，类型短名只出现在 `Type` 字段。正确顺序是先定下这个逻辑 ID，再生成其余声明：外部输入参数名按调用方对该资源的命名约定生成，约定中充当「逻辑 ID」的就是这个调用方给定的名称，不是类型短名，也不是裸属性名（`ClusterId`/`YamlContent`）；资源声明、条件挂载与输出 `Fn::GetAtt` 的目标全部锚定同一个逻辑 ID。名字错位会让参数绑定、条件挂载与输出引用整体错位。
- 参数的必填性只靠「不提供 `Default`」落实：官方语义是创建栈时未传值就查默认值，没有默认值即报错（[官方参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。因此「无默认值的必填参数」写成 `Type`（加上调用方指定的 `AllowedValues` 等约束）、省略 `Default` 即已完整，不需要也不应再写 `Required: true`：官方明确 `Required` 仅在前端体现必填展示效果、不影响参数验证，多写它不会让参数更必填，反而在调用方限定「只用要求的字段」时构成多余字段。除非调用方点名要求 `Required`，一律省略；`Description`、`Label` 同为展示类字段（`Description` 仅在对应语言的控制台体现），调用方未要求时同样不添加。
- `ClusterId` 不可更新：换集群等于换资源，不能靠更新栈把已发布的应用迁到另一个集群。`CreationMode`、`Stage`、`DefaultNamespace`、`ValidationMode` 同样不可更新，改这些开关需要替换资源；`YamlContent`、`RolePolicy`、`WaitUntil`、`DefaultNamespaceDeletion` 允许更新。
- 清单里若写了 `metadata.namespace`，其优先级高于 `DefaultNamespace`（官方摘要该段不完整，完整优先级规则见官方资源文档）；`DefaultNamespace` 未指定时为 `default`。
- `ClusterId` 同名出现在输入与返回两侧，含义不同：作为必填输入它标识目标集群，取值由调用方给定（既有集群时即调用方指定的集群 ID 参数，保持该绑定）；作为返回属性它是资源执行后返回的集群 ID。可用返回属性只有 `ClusterId` 与 `WaitUntilData`，不要套用集群类型的返回列表；输出写法见下节。

## 输出：读取本资源的返回属性

- 输出集群 ID 用 `Fn::GetAtt [<本资源逻辑ID>, "ClusterId"]`，取资源实际返回的属性，不要用输入参数代替资源返回值。`Fn::GetAtt` 第一个元素必须是本模板声明的本资源逻辑 ID，与挂条件的资源声明一致；`Ref` 资源本身不是读取指定返回属性的写法，只有 [GrantPermissions](knowledge://clouds/aliyun/products/cs/grant-permissions.md) 这类官方无 `Fn::GetAtt` 返回的资源才用 `Ref` 引用资源本身。
- 输出项只写官方输出语法允许的字段：`Value` 必填，`Description`、`Condition`、`Label`、`NoEcho` 等可选，完整定义见[官方输出语法](https://help.aliyun.com/zh/ros/user-guide/outputs)。ROS 输出没有 CloudFormation 风格的 `Export.Name` 导出字段，不要把调用方给定的资源名或逻辑 ID 挪作输出的「导出」配置；跨栈读取其他资源栈的输出用 [`Fn::GetStackOutput`](https://help.aliyun.com/zh/ros/user-guide/function-getstackoutput)。
- 调用方要求输出随资源同条件启用时，在输出项挂同一条件；条件不成立时资源不创建、输出也不产生，不额外添加调用方未要求的条件或字段。

## 集群里已有同名对象：Apply 还是 Normal

- `CreationMode` 为 `Normal`（默认）时只创建新对象，对象已存在就报错；因此"接管既有对象"的需求不能沿用默认值。
- 需要复用或更新既有对象时显式写 `Apply`，行为类似 `kubectl apply`：不存在则创建，存在则更新。
- 删除语义是选型的关键差异：`Apply` 下删除资源栈时，ROS 只删除本次新建的应用对象，不删除被更新的既有对象。删栈后集群里仍留着原有对象属预期行为，不是部署失败，也不要据此判断资源未清理。
- 反过来，若希望栈全权拥有对象生命周期（新建并随栈回收），使用 `Normal` 并接受"对象已存在即失败"的前提。

## 什么时候把 YAML 应用到集群：Stage

- 默认 `All`：创建、更新、删除三个阶段都会把清单应用到集群。
- 只需要在删除期执行（例如把清单当作清理动作）时设 `Delete`，此时创建与更新阶段不应用清单。
- 该开关不可更新，先按生命周期意图选定，再决定是否随栈更新反复应用同一份清单。

## 命名空间与删除边界

- `DefaultNamespaceDeletion` 为 `true` 时删除由 `DefaultNamespace` 指定的命名空间，但系统命名空间 `default`、`kube-node-lease`、`kube-public`、`kube-system`、`arms-prom` 无论该开关取值如何都不会被删除。
- 因此不要指望删栈清理系统命名空间；确需随栈回收命名空间时，使用自建业务命名空间并显式开启该开关。

## 权限：RolePolicy 的默认提权

- 默认 `EnsureAdminRoleAndBinding`：自动创建名为 `ros:application-admin:${user-id}` 的管理员角色并绑定当前用户。
- 已有受控 RBAC 或最小权限要求、不希望自动提权时，显式设 `None`，资源不做任何角色操作。
- 部署前确认当前用户角色关联的策略是否满足发布需要；该属性允许更新。

## 等待就绪与校验强度

- 需要等资源就绪再让栈继续时配置 `WaitUntil`：创建或更新开始后等待所有条件满足，官方约束列表长度 1~5；每项的 `Kind`、`Name`、`Operator` 必填，`Operator` 把期望值与 JsonPath 表达式结果比较，`ApiVersion`、`FirstMatch` 等其余字段以[官方 WaitUntil 定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusterapplication)为准。
- `ValidationMode` 为 `Basic` 时只做集群是否存在一类基本校验，只有 `Strict` 才在基本校验之外额外校验 `WaitUntil` 的合法性（默认取值以官方 schema 为准）。写了等待条件又希望提前暴露配置错误时显式选 `Strict`。
- 等待结果可经返回属性 `WaitUntilData` 输出。

## 易错边界

- 条件化部署只决定资源是否创建：条件成立时 `ClusterId` 与 `YamlContent` 仍须齐全，条件不成立时资源不创建，实际返回值在栈执行时才产生。
- 用 `Fn::Equals` 按参数取值开关部署时，取参数值的操作数必须写成 `{"Ref": "<参数名>"}`；把参数名直接写成裸字符串只是字面量常量，不会读取参数值，比较结果与用户输入无关（官方示例即以 `{"Ref": "参数名"}` 取参数值，见 [Fn::Equals](https://help.aliyun.com/zh/ros/user-guide/function-equals)）。字面量操作数写期望值本身，操作数先后顺序按调用方要求保留，不要因改写引用形式而调换顺序。
- 模板可解析、引用可解析不等于集群里已部署成功；对象是否就绪、是否被既有同名对象阻塞，需在集群侧核对。
- 集群网络、节点池、授权等配置属其他资源类型，不要写进本资源；本资源也不提供集群创建能力。

## 官方资料

- 资源定义、属性约束与 WaitUntil 字段：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusterapplication
- ROS 模板参数语法（`Default`、`Required`、`Description`、`Label` 等字段语义）：https://help.aliyun.com/zh/ros/user-guide/overview-10
- ROS 模板输出语法（输出项字段与条件挂载）：https://help.aliyun.com/zh/ros/user-guide/outputs
- 条件函数 `Fn::Equals` 语法与操作数示例：https://help.aliyun.com/zh/ros/user-guide/function-equals
- 跨栈读取输出 `Fn::GetStackOutput`：https://help.aliyun.com/zh/ros/user-guide/function-getstackoutput
- ACK 产品文档：https://help.aliyun.com/zh/ack/
