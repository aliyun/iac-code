# 创建 NLS 项目并引用项目标识

产品入口：[智能语音交互 NLS](knowledge://clouds/aliyun/products/nls/nls.md)。

## 何时创建或复用

- 同栈创建：项目生命周期需要由 ROS 管理，或栈内资源与 Outputs 需要从同一项目取得 `AppKey`、`ProjectId`。此时声明 `ALIYUN::NLS::Project`，并按业务需要输出项目标识。
- 复用既有项目：应用只需要既有项目能力，且项目不由本次栈变更管理。当前资源定义未提供导入既有项目的属性；不要为“复用”虚构导入机制。由调用方或参数提供既有 `AppKey`、`ProjectId`，并在栈外核对项目归属、区域与配置。
- 判断依据是生命周期归属和引用关系，不是字段数量。为了拿标识创建新项目会破坏既有资源边界；为了“统一交付”重复创建项目会引入多余项目和管理成本。
- 只在部分环境创建项目时，项目资源与引用其输出的 Outputs 使用相同 `Condition`，详见[按环境条件化创建 NLS 项目](knowledge://clouds/aliyun/products/nls/conditional-deployment.md)。

## 依赖与引用

- 当前[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)未列出必填前置资源或配套资源，项目可作为栈内独立资源声明；不要附加网络、计算或其他依赖。
- `Name` 是 ROS 资源唯一的必填属性；`ProjectType`、`Description` 和 `SdkType` 可选。业务指定了项目类型时，显式传入 `ProjectType`。字段取值与不可更新边界见[选择 NLS 项目类型与 SDK 类型](knowledge://clouds/aliyun/products/nls/select-project-type-and-sdk.md)。
- 调用方显式指定的参数绑定优先，仅对未指定输入按约定命名生成参数；输出仅用官方确认的 `AppKey` 与 `ProjectId`。绑定条件、`Fn::GetAtt` 写法、`Ref` 边界与逐项复核见[项目输入条件与输出引用](knowledge://clouds/aliyun/products/nls/project-inputs-and-output-references.md)。
- 变更既有项目配置或改由新模板、新栈交付属于迁移，顺序与既有项目保护见[项目配置迁移与既有项目保护](knowledge://clouds/aliyun/products/nls/migrate-project-configuration.md)。

## 容易踩的坑

- 引用条件化项目的输出时，资源与 Outputs 使用不同条件，导致非目标环境解析不存在的资源。
- 为没有依赖要求的项目附加配套资源，或把 API/SDK 参数层级误写成 ROS 嵌套属性。
- 为复用既有项目声明新资源，实际创建出新的项目并改变调用归属。

## 官方资料

- [ALIYUN::NLS::Project 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)
- [创建和管理智能语音交互项目](https://help.aliyun.com/zh/isi/user-guide/manage-projects/)
