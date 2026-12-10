# 创建 NLS 项目并引用项目标识

## 何时创建或复用

- 同栈创建：项目生命周期需要由 ROS 管理，或栈内资源与 Outputs 需要从同一项目取得 `AppKey`、`ProjectId`。此时声明 `ALIYUN::NLS::Project`，并按业务需要输出项目标识。
- 复用既有项目：应用只需要既有项目能力，且项目不由本次栈变更管理。当前资源定义未提供导入既有项目的属性；不要为“复用”虚构导入机制。由调用方或参数提供既有 `AppKey`、`ProjectId`，并在栈外核对项目归属、区域与配置。
- 判断依据是生命周期归属和引用关系，不是字段数量。为了拿标识创建新项目会破坏既有资源边界；为了“统一交付”重复创建项目会引入多余项目和管理成本。
- 只在部分环境创建项目时，项目资源与引用其输出的 Outputs 使用相同 `Condition`，详见[按环境条件化创建 NLS 项目](knowledge://clouds/aliyun/products/nls/conditional-deployment.md)。

## 依赖与引用

- 当前[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)未列出必填前置资源或配套资源，项目可作为栈内独立资源声明；不要附加网络、计算或其他依赖。
- 必填输入为 `Name` 与 `ProjectType`；字段取值与不可更新边界见[选择 NLS 项目类型与 SDK 类型](knowledge://clouds/aliyun/products/nls/select-project-type-and-sdk.md)。
- 官方确认的 `Fn::GetAtt` 输出属性只有 `AppKey` 与 `ProjectId`。局部写法：

```json
{"Fn::GetAtt": ["<项目资源逻辑ID>", "ProjectId"]}
```

- 第一个元素必须是本栈已声明的 `ALIYUN::NLS::Project` 资源逻辑 ID，第二个元素逐字使用官方输出属性名。调用侧用 `AppKey` 标识项目时，不要只输出 `ProjectId`。
- 资源 `Ref` 的返回语义未在当前资源定义中列出。业务依赖返回值时先查官方定义；未确认前优先使用已确认的 `Fn::GetAtt` 输出。
- 项目的四个输入属性均不允许更新。需要变更项目类型、SDK、名称或描述时，先核对替换行为、下游引用和调用方影响，不要假定原地修改生效。

## 容易踩的坑

- 引用条件化项目的输出时，资源与 Outputs 使用不同条件，导致非目标环境解析不存在的资源。
- 为没有依赖要求的项目附加配套资源，或把 API/SDK 参数层级误写成 ROS 嵌套属性。
- 用 `Ref` 代替 `Fn::GetAtt` 获取属性，或臆造 `AppKey`、`ProjectId` 之外的输出属性名。
- 只输出 `ProjectId` 而调用侧实际需要 `AppKey`，下游无法定位调用项目。
- 为复用既有项目声明新资源，实际创建出新的项目并改变调用归属。

## 官方资料

- [ALIYUN::NLS::Project 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)
- [创建和管理智能语音交互项目](https://help.aliyun.com/zh/isi/user-guide/manage-projects/)
