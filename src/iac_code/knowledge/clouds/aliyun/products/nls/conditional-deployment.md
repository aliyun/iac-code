# 按环境条件化创建 NLS 项目

## 何时采用

- 多个环境共用同一套 ROS 模板，但 NLS 项目只在指定环境或开关状态下创建，需要避免非目标环境出现多余项目。
- 希望保留模板结构并让项目创建跟随部署策略，而不是为每个环境复制一份模板。
- 条件化创建是 ROS 通用能力，不是 NLS 字段约束。是否采用由生命周期与环境策略决定；条件本身不改变 `ALIYUN::NLS::Project` 的必填属性、枚举或更新约束。

## 依赖什么

- 一个 String 参数承载环境或开关取值，取值由调用方提供；业务不需要默认值时不要添加参数 `Default`。
- 每个需要区分的取值声明一个 `Conditions` 条件，用 `Fn::Equals` 比较“参数引用”和“对应环境值”。局部写法：

```json
{"Fn::Equals": [{"Ref": "<环境参数>"}, "<环境值>"]}
```

- 项目资源与引用该项目的 Outputs 分别通过 `Condition` 挂接同一条件；其他依赖该项目的资源也应保持一致，避免资源未创建时引用不存在。
- 字段取值仍按[选择 NLS 项目类型与 SDK 类型](knowledge://clouds/aliyun/products/nls/select-project-type-and-sdk.md)与[创建 NLS 项目并引用项目标识](knowledge://clouds/aliyun/products/nls/create-and-reference-project.md)执行，不因条件化而放宽或额外推断。

## 容易踩的坑

- 只给资源加条件，输出未加相同条件，导致非目标环境解析不存在的项目。
- 条件表达式操作数顺序被改写，或把参数引用写成字面量、环境值写成引用。
- 按示例自造环境值、条件名或参数名，覆盖业务指定的取值集合与顺序。
- 把条件当作字段校验；条件只控制是否创建，`Name`、`ProjectType` 等仍按资源定义执行。
- 在条件化项目中额外添加未要求的依赖或可选属性。

## 官方资料

- [ALIYUN::NLS::Project 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)
- 条件函数与参数语法属于 ROS 通用模板语法，以[ROS 官方文档](https://help.aliyun.com/zh/ros/)为准；通用写法另见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
