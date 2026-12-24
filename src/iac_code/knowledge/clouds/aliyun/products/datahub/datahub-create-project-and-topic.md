# 创建与复用 DataHub 项目和主题

返回产品入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。本页补充入口未展开的命名/描述取值校验、复用取舍与地域边界；类型、必填属性清单与已核实输出以入口为准，不在此重复。

## 何时采用

需要校验名称/描述最终值是否合规、在复用已有项目与同栈创建之间取舍，或确认可创建地域时读本页。名称与描述均经参数传入且调用方未给定字面值时，入口已足够定稿，不必展开本页。

## 资源关系与依赖

- `ALIYUN::DATAHUB::Project` 是创建数据总线项目的顶层容器资源，可独立创建（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `ALIYUN::DATAHUB::Topic` 必须归属某个 Project，`Properties.ProjectName` 取值须与目标项目的 `ProjectName` 完全一致；目标项目名自身按 Project 命名规则生效（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。所属项目既可同模板创建，也可是已存在项目，“必须同模板创建 Project”不是产品限制。
- 地域：Project 与 Topic 资源文档均列明可创建地域，常见示例包括中国（杭州）、上海、北京、张家口、深圳，以及新加坡、马来西亚（吉隆坡）、德国（法兰克福）。示例不是部署白名单，跨地域部署前按官方当前清单核对（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。

## 复用已有项目还是同栈创建

- **复用已有项目**：项目已存在或名称由调用方提供时选此路径，模板中不声明 Project 资源，避免栈管理不属于自己的项目。
- **同栈创建**：需要一并编排项目生命周期时选此路径，Topic 的 `Properties.ProjectName` 写为 `{"Fn::GetAtt": ["<Project逻辑ID>", "ProjectName"]}`，引用 Project 输出属性即自动建立隐式依赖，ROS 先创建被引用资源。
- 无属性引用但仍需保证创建顺序时，在 Topic 资源上用 `"DependsOn": "<Project逻辑ID>"` 显式声明。
- 必填性不因取值来源改变：经参数传入的必填属性仍须逐项绑定并出现在 `Properties` 中。官方正文与 schema 摘要都未列出的属性不推断存在或可选；Project 官方只列 `ProjectName` 与 `Comment`，没有已核实的可选属性。

## Project 的命名与描述约束

约束作用于属性最终取值：字面量按字面值，`Ref` 参数按调用方最终传入值；参数名、默认值或参数声明都不能替代最终值核对。

- `ProjectName` 必填且不可更新：长度 3～32 个字符，以小写英文字母开头，可包含数字、英文字母（区分大小写）和下划线 `_`（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `Comment` 必填且不可更新：长度 3～1024 个字节，计量单位是字节而非字符。最终值为空字符串或不足 3 字节（例如 2 字节）不合规，3 与 1024 字节是合规边界，超过 1024 字节不合规；含多字节字符时字节数大于字符数，1024 个字符不必然合规。做成参数时不得设置会放行空描述或不足 3 字节的默认值（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- 该字节口径只适用于 Project 的 `Comment`，不推广到 Topic。官方正文写明 3～1024 字节；schema 摘要只显示上限 1024 时是不完整证据，不能据此恢复“官方无最小长度”的旧结论。

## Topic 的描述与归属

- Topic 的 `Comment` 必填且不可更新：官方 Topic 正文列明长度 3～1024 个字符，按字符计；Project 的 `Comment` 按 3～1024 字节计。两者数值范围相同但计量单位不同，不得把 Project 的字节口径套用到 Topic 的描述属性或其传入参数，也不得反向套用（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)、[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- Topic 的 `ProjectName` 是目标项目名，按上文 Project 命名规则核对；`TopicName` 按主题自身规则核对（首字母可大写、英文字母区分大小写），完整规则、大小写比对与迁移判定见[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)。
- 配置迁移与既有资源保护见[保护既有 DataHub 主题配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-config-protection.md)；记录类型与存储配置见[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)。
