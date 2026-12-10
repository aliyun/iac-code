# 智能媒体管理（IMM）

阿里云智能媒体管理（Intelligent Media Management，IMM）与对象存储（OSS）、表格存储（Tablestore）等存储产品无缝结合，为云上文档、音视频、图片等数据提供一站式数据分析、处理、检索与管理能力，覆盖文档格式转换与预览、图片内容识别、人脸检测与人脸搜索、二维码检测等，常用于媒资管理、智能网盘、社交应用、图库图床等业务（[什么是智能媒体管理](https://help.aliyun.com/zh/imm/product-overview/what-is-imm)、[产品主页](https://help.aliyun.com/zh/imm/)）。

这些能力的管理单元是 IMM 项目（Project）：数据集与媒体处理都组织在项目之下。ROS 通过 `ALIYUN::IMM::Project` 与 `ALIYUN::IMM::Project2` 创建项目。本页与专题覆盖这两种类型的选型、创建、配额与授权配置及离线字段核对，不验证云端库存、RAM 授权状态或部署结果。

## 核心选型

- 需要数据集/项目容量配额（`DatasetMax*`、`ProjectMaxDatasetCount`）、项目描述 `Description` 或工作流模板 `TemplateId` 时，选 `ALIYUN::IMM::Project2`；只需创建项目并授权访问时，可用属性集更小的 `ALIYUN::IMM::Project`。调用方或既有模板已明确指定类型时逐字沿用，维护既有模板不改动资源类型与属性名，两者不互相替代。
- 必填项目名属性不同：`ALIYUN::IMM::Project` 用 `Project`，`ALIYUN::IMM::Project2` 用 `ProjectName`；`Fn::GetAtt` 可用输出属性也分别为 `Project` 与 `ProjectName`，混用会导致模板校验失败。逐项差异、命名约束与字段存疑时的核对方法见[选择项目资源类型](knowledge://clouds/aliyun/products/imm/project-type-selection.md)。

## 关键约束与操作判断

- **复用已有项目还是同栈创建**：项目已由其他栈或手工管理时，用 `String` 参数传入项目名引用，不在本栈重复声明项目资源；项目应随本栈创建销毁时，声明资源并导出项目名。写法、条件创建与输出判断见[创建项目并导出项目标识](knowledge://clouds/aliyun/products/imm/project-creation-and-outputs.md)。
- **容量配额与访问授权**：配额仅 `ALIYUN::IMM::Project2` 提供，部分为官方标注的预留（reserved）配置，未经确认不要填写或依赖；IMM 访问 OSS 等其他云资源依赖 `ServiceRole` 指定的 RAM 角色，授权缺失在运行期才暴露。范围、默认值与授权前提见[配置项目容量配额与访问授权](knowledge://clouds/aliyun/products/imm/project-quota-and-access.md)。
- **证据不全不臆测**：IMM OpenAPI `CreateProject` 的参数名恰为 `ProjectName`，不得凭 API/SDK 参数名推断 ROS 属性名、必填性或层级；离线摘录中被截断的命名细则、默认值与预留说明只作常见示例，不当完整枚举或校验白名单，精确值查官方资源文档或 ROS `GetResourceType`，各专题在相应位置给出查询入口。
